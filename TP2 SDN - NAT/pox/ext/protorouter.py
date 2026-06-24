# Import some POX stuff
from pox.core import core                       # Main POX object
import pox.openflow.libopenflow_01 as of        # OpenFlow 1.0 library
from pox.lib.addresses import EthAddr, IPAddr   # Address types
from pox.lib.packet import arp
from pox.lib.packet.ethernet import ethernet

log = core.getLogger()
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
RESET = "\033[0m"


def log_color(color, msg):
    log.info(f"{color}{msg}{RESET}")


PRIVATE_SUBNET = IPAddr("192.168.1.0")      # Red interna
PRIVATE_MASK = 24                           # Máscara de la red interna
PRIVATE_IP = IPAddr("192.168.1.254")        # IP del router en la red privada
PUBLIC_IP = IPAddr("200.0.0.254")           # IP del router en la red pública
PUBLIC_MAC = EthAddr("00:00:00:aa:aa:aa")   # MAC del router hacia la red pública
PRIVATE_MAC = EthAddr("00:00:00:bb:bb:bb")  # MAC del router hacia la red privada
PUBLIC_PORT = 1                             # Puerto del switch conectado a la red pública


# puertos efímeros
MIN_PUBLIC_PORT = 1024
MAX_PUBLIC_PORT = 65535

# H1_MAC = EthAddr("00:00:00:00:00:01")

class ProtoRouter(object):
    def __init__(self, connection):
        self.connection = connection
        connection.addListeners(self)

        self.arp_table = {}
        self.nat_table = {}
        self.pending_packets = {}
        self.free_ports = set(range(MIN_PUBLIC_PORT, MAX_PUBLIC_PORT+1))

    def _handle_PacketIn(self, event):
        packet = event.parsed
        if not packet.parsed:
            log.warning("[DROP] PacketIn con trama no reconocida. POX no pudo decodificar el paquete.")
            return

        # Logica para manejar ARP
        if packet.type == ethernet.ARP_TYPE:
            arp_packet = packet.next

            self.arp_table[arp_packet.protosrc] = arp_packet.hwsrc
            if arp_packet.protosrc in self.pending_packets: # al tener una MAC nueva, procesamos los paquetes pendientes para esa IP
                for pending_event in self.pending_packets.pop(arp_packet.protosrc):
                    self.handle_ip(pending_event)    
            log_color(GREEN, f"[ARP] Aprendido: {arp_packet.protosrc} es {arp_packet.hwsrc}")

            if arp_packet.opcode == arp.REQUEST:
                if arp_packet.protodst == PRIVATE_IP or arp_packet.protodst == PUBLIC_IP:
                    reply = arp()
                    reply.opcode = arp.REPLY
                    reply.protosrc = arp_packet.protodst
                    reply.protodst = arp_packet.protosrc
                    reply.hwdst = arp_packet.hwsrc

                    reply.hwsrc = PRIVATE_MAC if arp_packet.protodst == PRIVATE_IP else PUBLIC_MAC

                    ethernet_packet = ethernet(type=ethernet.ARP_TYPE, src=reply.hwsrc, dst=arp_packet.hwsrc)
                    ethernet_packet.set_payload(reply)

                    msg = of.ofp_packet_out()
                    msg.data = ethernet_packet.pack()
                    msg.actions.append(of.ofp_action_output(port=event.port))
                    self.connection.send(msg)
                    log_color(CYAN, f"[ARP] Enviada respuesta a {arp_packet.protosrc}")
            return

        if packet.type == ethernet.IP_TYPE:
            self.handle_ip(event)
        else:
            log_color(YELLOW, f"Paquete ignorado: protocolo distinto de IPv4.")

    def send_arp_request(self, ip_to_resolve, out_port):
        """Genera un ARP Request para una IP específica por un puerto dado."""
        request = arp()
        request.hwsrc = PUBLIC_MAC if out_port == PUBLIC_PORT else PRIVATE_MAC
        request.protosrc = PUBLIC_IP if out_port == PUBLIC_PORT else PRIVATE_IP
        request.protodst = ip_to_resolve
        request.opcode = arp.REQUEST

        ethernet_packet = ethernet(type=ethernet.ARP_TYPE, src=request.hwsrc, dst=EthAddr("ff:ff:ff:ff:ff:ff"))
        ethernet_packet.set_payload(request)

        msg = of.ofp_packet_out()
        msg.data = ethernet_packet.pack()
        msg.actions.append(of.ofp_action_output(port=out_port))
        self.connection.send(msg)
        log_color(CYAN, f"[ARP] Enviada consulta por {ip_to_resolve}")


    def get_next_port(self, preferred=None):
        # Intentamos usar el puerto de origen primero
        if preferred is not None and preferred in self.free_ports:
            self.free_ports.discard(preferred)
            return preferred
        return None if not self.free_ports else self.free_ports.pop()


    def handle_ip(self, event):
        packet = event.parsed
        ip_pkt = packet.next
        in_port = event.port

        log_color(
            YELLOW, f"RECIBIDO: {ip_pkt.srcip} → {ip_pkt.dstip} | "
            f"MAC: {packet.src} → {packet.dst} | In Port: {in_port}")

        if ip_pkt.protocol not in (ip_pkt.TCP_PROTOCOL, ip_pkt.UDP_PROTOCOL):
            log_color(YELLOW, f"Paquete ignorado: protocolo distinto de TCP/UDP.")
            return

        t_pkt = ip_pkt.next

        # trafico saliente
        if ip_pkt.srcip.inNetwork(PRIVATE_SUBNET, PRIVATE_MASK):
            log_color(GREEN, f"MATCH: {ip_pkt.srcip} pertenece a la red privada {PRIVATE_SUBNET}/{PRIVATE_MASK}")

            key = (ip_pkt.srcip, t_pkt.srcport, ip_pkt.protocol)

            if key not in self.nat_table:

                new_public_port = self.get_next_port(t_pkt.srcport)
                if new_public_port is None:
                    log_color(RED, f"[NAT] Sin puertos públicos disponibles. Flujo {ip_pkt.srcip}:{t_pkt.srcport} descartado")
                    return

                self.nat_table[key] = new_public_port
                self.nat_table[new_public_port] = key

                log_color(GREEN, f"[NAT] Nuevo mapeo: {ip_pkt.srcip}:{t_pkt.srcport} -> Port {new_public_port}")

            public_port_assigned = self.nat_table[key]

            if ip_pkt.dstip not in self.arp_table: # si no tenemos la MAC de destino, enviamos un ARP request y guardamos el paquete pendiente
                if ip_pkt.dstip not in self.pending_packets:
                    self.pending_packets[ip_pkt.dstip] = []
                    self.send_arp_request(ip_pkt.dstip, PUBLIC_PORT)
                    log_color(YELLOW, f"[ARP] MAC de {ip_pkt.dstip} desconocida: Se envía consulta ARP")
                self.pending_packets[ip_pkt.dstip].append(event)
                return

            dst_mac = self.arp_table[ip_pkt.dstip]

            # Instalar Flujo Saliente
            fm = of.ofp_flow_mod()
            fm.idle_timeout = 10
            fm.flags |= of.OFPFF_SEND_FLOW_REM # para que el controlador se entere que el flujo saliente expiro

            # Filtro (Saliente)
            fm.match.nw_src = ip_pkt.srcip
            fm.match.nw_dst = ip_pkt.dstip
            fm.match.dl_type = 0x800  # IPv4
            fm.match.in_port = in_port
            fm.match.nw_proto = ip_pkt.protocol
            fm.match.tp_src = t_pkt.srcport
            fm.match.tp_dst = t_pkt.dstport


            # Acción (Saliente)
            fm.actions.append(of.ofp_action_dl_addr.set_src(PUBLIC_MAC))
            fm.actions.append(of.ofp_action_dl_addr.set_dst(dst_mac))
            fm.actions.append(of.ofp_action_nw_addr.set_src(PUBLIC_IP))
            fm.actions.append(of.ofp_action_tp_port.set_src(public_port_assigned))
            fm.actions.append(of.ofp_action_output(port=PUBLIC_PORT))
            self.connection.send(fm)

            #   if es entrante
            # Instalar Flujo Entrante (para respuesta)
            fm_back = of.ofp_flow_mod()
            fm_back.idle_timeout = 10
            fm_back.flags |= of.OFPFF_SEND_FLOW_REM

            # Filtro (Entrante)
            fm_back.match.dl_type = 0x800  # IPv4
            fm_back.match.in_port = PUBLIC_PORT
            fm_back.match.nw_proto = ip_pkt.protocol
            fm_back.match.nw_dst = PUBLIC_IP
            fm_back.match.tp_dst = public_port_assigned

            # Acción (Entrante)
            fm_back.actions.append(of.ofp_action_dl_addr.set_src(PRIVATE_MAC))
            fm_back.actions.append(of.ofp_action_dl_addr.set_dst(packet.src))
            fm_back.actions.append(of.ofp_action_nw_addr.set_dst(ip_pkt.srcip))
            fm_back.actions.append(of.ofp_action_tp_port.set_dst(t_pkt.srcport))
            fm_back.actions.append(of.ofp_action_output(port=in_port))

            self.connection.send(fm_back)

            # Reenviar paquete actual con MACs actualizadas (Los posteriores pasan por flujo)

            msg = of.ofp_packet_out()
            msg.in_port = event.port # se necesita saber desde que puerto llego el paquete para reenviarlo correctamente
            msg.data = event.ofp
            msg.actions = fm.actions
            log_color(CYAN, f"ENVIANDO: {ip_pkt.srcip} → {ip_pkt.dstip} | MAC: {PUBLIC_MAC} → {dst_mac} | Out Port: {PUBLIC_PORT}")
            self.connection.send(msg)

        else:
            log_color(RED, f"NO MATCH: {ip_pkt.srcip} no pertenece a {PRIVATE_SUBNET}/{PRIVATE_MASK}")


    def _handle_FlowRemoved(self, event):
        msg = event.ofp
        # Verificar si la regla que expiró es la entrante (in_port == PUBLIC_PORT)
        if msg.match.in_port == PUBLIC_PORT and msg.match.tp_dst is not None:
            assigned_port = msg.match.tp_dst
            if assigned_port in self.nat_table:
                key = self.nat_table[assigned_port]
                del self.nat_table[assigned_port]
                del self.nat_table[key]
                self.free_ports.add(assigned_port)
                log_color(YELLOW, f"[NAT] Flujo expirado (Timeout). Puerto público {assigned_port} liberado.")


def launch():

    def start_switch(event):
        log_color(YELLOW, f"Iniciando ProtoRouter para Switch {event.connection.dpid}")
        ProtoRouter(event.connection)

    core.openflow.addListenerByName("ConnectionUp", start_switch)
