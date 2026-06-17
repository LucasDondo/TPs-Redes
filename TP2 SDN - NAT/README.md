# 💱 TP2 SDN - NAT

## 👋🏼 Preparación

Para poder usar POX, usaremos la última versión de Python soportada por POX. A menos que tengas una versión vieja de Ubuntu y por ende ya tengas instalado Python 3.9 o que lo puedas instalar con `sudo apt install -y python3.9`… Lo que vamos a hacer es lo siguiente para poder instalar Python 3.9 en tu sistema:

```bash
sudo add-apt-repository ppa:deadsnakes/ppa && sudo apt update && sudo apt install -y python3.9-full
```

## 🧰 Uso

Desde una terminal, ejecutamos POX: `python3.9 pox/pox.py protorouter` (notar que usamos `python3.9`, no `python3`, para evitar usar versiones no soportadas por POX). En otra terminal, iniciamos MiniNet: `sudo python3 topo.py`.

Para probar la conectividad básica, podemos ejecutar `h2 ping h1` en la CLI de MiniNet.
