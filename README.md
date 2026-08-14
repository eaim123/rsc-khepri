# RSC MacLab

**Network Identity & MAC Laboratory**

RSC MacLab es una herramienta para GNU/Linux orientada al análisis, generación y modificación controlada de direcciones MAC.

## Características

- Detección de interfaces de red.
- MAC actual y MAC permanente.
- Análisis de OUI y fabricante.
- Generación de MAC aleatoria.
- Generación conservando OUI.
- Generación por fabricante.
- Validación de MAC manual.
- Restauración de MAC permanente.
- Motor nativo propio escrito en C.
- GUI con PySide6.
- Integración con Kali Linux.

## Motor nativo

Código fuente:

`native/rsc_maclab_helper.c`

RSC MacLab no utiliza macchanger como backend para realizar el cambio de MAC.

## Construcción

`./build-deb.sh`

## Instalación

`sudo apt install ./rsc-maclab_0.1.0_amd64.deb`

## Uso

`rsc-maclab start`

`rsc-maclab status`

`rsc-maclab version`

## Versión

RSC MacLab 0.1.0

Desarrollado por Eddy Infante M.
