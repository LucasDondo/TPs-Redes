# 💱 TP2 SDN - NAT

## 📖 Lecturas/Conceptos útiles

### [OpenFlow](https://en.wikipedia.org/wiki/OpenFlow)

Es un protocolo de comunicación que otorga acceso al _forwarding plane_ de un _switch_/_router_, permitiendo a los controladores determinar el _path_ de los paquetes. Así, se logra un sofisticado _traffic management_ (razón por la cual sus creadores lo definen como un elemento clave para las SDN). Cuando hace su trabajo de administrar de manera remota la _forwarding table_ de un _switch_, puede agregar, modificar o eliminar las _packet matching rules and actions_ por un determinado _lifetime_.

### [ARP (_Address Resolution Protocol_)](https://en.wikipedia.org/wiki/Address_Resolution_Protocol)

Es un protocolo de comunicación para **descubrir la dirección de capa de enlace** (como la MAC) a partir de la dirección del _Internet layer_ (como la IP). Es un _request-response protocol_. Todo lo que comunica ocurre entre _hosts_ de una misma red.

Clave leer [el ejemplo](https://en.wikipedia.org/wiki/Address_Resolution_Protocol#Example) para entender cómo funciona y el por qué y cómo es parte de este proyecto.

## 👋🏼 Preparación

Para poder usar POX, necesitamos la última versión de Python soportada por POX. A menos que tengas una versión vieja de Ubuntu y por ende ya tengas instalado Python 3.9 o que lo puedas instalar con `sudo apt install -y python3.9`… Lo que vamos a hacer es lo siguiente para poder instalar Python 3.9 en tu sistema:

```bash
sudo add-apt-repository ppa:deadsnakes/ppa && sudo apt update && sudo apt install -y python3.9-full
```

## 🧰 Uso

Desde una terminal, ejecutamos POX: `python3.9 pox/pox.py protorouter` (notar que usamos `python3.9`, no `python3`, para evitar usar versiones no soportadas por POX). En otra terminal, iniciamos MiniNet: `sudo python3 mininet/topology.py`.

Para probar la conectividad básica, podemos ejecutar `h2 ping h1` en la CLI de MiniNet.
