#!/usr/bin/python3

from mininet.node import RemoteController
from mininet.log import setLogLevel
from mininet.term import tunnelX11
from mininet.net import Mininet
from mininet.link import TCLink
from mininet.topo import Topo
from mininet.log import error
from mininet.cli import CLI


#                                      Tráfico Saliente
#
#                                      <---------------
#
#                           Red Pública                Red Privada
#
#
#                              port 1                     port 2
#        ┌───────┐     IP:  200.0.0.254        /\  IP: 192.168.1.254          ┌───────┐
#        │       │     MAC: 00.00.00.aa.aa.aa /  \ MAC:00.00.00.bb.bb.bb      │       │
#        │  h1   ├───────────────────────────/ s1 \───────────────────────────│  h2   │
#        └───────┘                           \    /                           └───────┘
#       /       /                             \  /                           /       /
#      ─────────                               \/                           ─────────
#  IP:  200.0.0.1/24                                                    IP:  192.168.1.2/24
#  DG:  200.0.0.254                                                     DG:  192.168.1.254
#  MAC: 00:00:00:00:00:01                                               MAC: 00:00:00:00:00:02
#


class NATTopo(Topo):
    def build(self):
        s1 = self.addSwitch('s1')

        h1 = self.addHost('h1', ip='200.0.0.1/24', mac='00:00:00:00:00:01',
                          defaultRoute='via 200.0.0.254')

        h2 = self.addHost('h2', ip='192.168.1.2/24', mac='00:00:00:00:00:02',
                          defaultRoute='via 192.168.1.254')
        h3 = self.addHost('h3', ip='192.168.1.3/24', mac='00:00:00:00:00:03',
                          defaultRoute='via 192.168.1.254')

        self.addLink(h1, s1)
        self.addLink(h2, s1)
        self.addLink(h3, s1)


class CustomCLI(CLI):
    """
    AI-generated with the sole purpose of providing us with a better `xterm`
    experience; mainly because the default's font size is too small.
    """

    def _make_xterm(self, node):
        display, tunnel = tunnelX11(node, None)
        if display is None:
            return []

        command = [
            'xterm',
            '-title', '"%s"' % node.name,
            '-fa', 'Monospace',
            '-fs', "10",
            '-display', display,
            '-e', 'env TERM=ansi bash'
        ]
        terminal = node.popen(command)
        return [tunnel, terminal] if tunnel else [terminal]

    def do_xterm(self, line, term='xterm'):
        """Spawn xterm(s) for the given node(s) with custom font size."""
        if term != 'xterm':
            return super().do_xterm(line, term=term)

        args = line.split()
        if not args:
            error('Usage: `xterm server client1 …`\n')
            return

        for arg in args:
            if arg not in self.mn:
                error("node '%s' not in network\n" % arg)
                continue
            node = self.mn[arg]
            self.mn.terms += self._make_xterm(node)


def run():
    topo = NATTopo()
    net = Mininet(topo=topo, controller=RemoteController, link=TCLink)
    net.start()

    # Deshabilita IPv6 en hosts
    for host in net.hosts:
        host.cmd("sysctl -w net.ipv6.conf.all.disable_ipv6=1")
        host.cmd("sysctl -w net.ipv6.conf.default.disable_ipv6=1")
        host.cmd("sysctl -w net.ipv6.conf.lo.disable_ipv6=1")

    # Deshabilita IPv6 en switch
    s1 = net.get('s1')
    s1.cmd("sysctl -w net.ipv6.conf.all.disable_ipv6=1")
    s1.cmd("sysctl -w net.ipv6.conf.default.disable_ipv6=1")
    s1.cmd("sysctl -w net.ipv6.conf.lo.disable_ipv6=1")

    # Entradas ARP para debug (TODO: Usar Protocolo ARP)
    # net.get('h1').setARP('200.0.0.254', '00:00:00:aa:aa:aa')
    # net.get('h2').setARP('192.168.1.254', '00:00:00:bb:bb:bb')
    # net.get('h3').setARP('192.168.1.254', '00:00:00:bb:bb:bb')

    CustomCLI(net)
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    run()
