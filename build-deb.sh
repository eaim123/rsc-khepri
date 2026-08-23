#!/bin/bash

set -euo pipefail

APP="rsc-maclab"
VERSION="0.1.0"
ARCH="amd64"

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_ROOT="$PROJECT_DIR/build-deb"
PACKAGE_ROOT="$BUILD_ROOT/${APP}_${VERSION}_${ARCH}"
DIST_DIR="$PROJECT_DIR/dist"

APP_DIR="$PACKAGE_ROOT/opt/rsc-maclab"
BIN_DIR="$PACKAGE_ROOT/usr/bin"
DESKTOP_DIR="$PACKAGE_ROOT/usr/share/applications"
ICON_DIR="$PACKAGE_ROOT/usr/share/icons/hicolor/256x256/apps"
DEBIAN_DIR="$PACKAGE_ROOT/DEBIAN"
WHEEL_DIR="$APP_DIR/wheels"

echo "============================================"
echo "RSC MACLAB - BUILD DEB"
echo "============================================"

echo
echo "===== LIMPIANDO BUILD ANTERIOR ====="

rm -rf "$BUILD_ROOT"
mkdir -p \
    "$APP_DIR" \
    "$BIN_DIR" \
    "$DESKTOP_DIR" \
    "$ICON_DIR" \
    "$DEBIAN_DIR" \
    "$WHEEL_DIR" \
    "$DIST_DIR"

echo
echo "===== COPIANDO APLICACIÓN ====="

mkdir -p \
    "$APP_DIR/rsc_maclab/core" \
    "$APP_DIR/rsc_maclab/gui" \
    "$APP_DIR/rsc_maclab/cli" \
    "$APP_DIR/rsc_maclab/assets" \
    "$APP_DIR/rsc_maclab/data" \
    "$APP_DIR/native"

cp \
    "$PROJECT_DIR/rsc_maclab/__init__.py" \
    "$PROJECT_DIR/rsc_maclab/version.py" \
    "$APP_DIR/rsc_maclab/"

cp \
    "$PROJECT_DIR/rsc_maclab/core/"*.py \
    "$APP_DIR/rsc_maclab/core/"

cp \
    "$PROJECT_DIR/rsc_maclab/gui/__init__.py" \
    "$PROJECT_DIR/rsc_maclab/gui/main.py" \
    "$APP_DIR/rsc_maclab/gui/"

cp \
    "$PROJECT_DIR/rsc_maclab/cli/__init__.py" \
    "$APP_DIR/rsc_maclab/cli/"

if compgen -G \
    "$PROJECT_DIR/rsc_maclab/data/*" \
    >/dev/null
then
    cp -a \
        "$PROJECT_DIR/rsc_maclab/data/." \
        "$APP_DIR/rsc_maclab/data/"
fi

cp \
    "$PROJECT_DIR/rsc_maclab/assets/rsc-maclab.png" \
    "$APP_DIR/rsc_maclab/assets/"

if [ -f \
    "$PROJECT_DIR/rsc_maclab/assets/interfaz-maclab.png" \
]; then
    cp \
        "$PROJECT_DIR/rsc_maclab/assets/interfaz-maclab.png" \
        "$APP_DIR/rsc_maclab/assets/"
fi

echo
echo "===== COMPILANDO MOTOR NATIVO ====="

gcc \
    -Wall \
    -Wextra \
    -O2 \
    "$PROJECT_DIR/native/rsc_maclab_helper.c" \
    -o "$APP_DIR/native/rsc-maclab-helper"

chmod 755 \
    "$APP_DIR/native/rsc-maclab-helper"

echo
echo "===== PREPARANDO DEPENDENCIAS PYTHON ====="

BUILD_VENV="$BUILD_ROOT/.build-venv"

python3 -m venv "$BUILD_VENV"

"$BUILD_VENV/bin/python" \
    -m pip install \
    --upgrade pip

"$BUILD_VENV/bin/python" \
    -m pip download \
    --only-binary=:all: \
    --dest "$WHEEL_DIR" \
    "PySide6==6.11.2" \
    "psutil==7.2.2"

rm -rf "$BUILD_VENV"

echo
echo "===== LANZADOR ====="

cat > "$BIN_DIR/rsc-maclab" <<'LAUNCHER'
#!/bin/bash

set -e

APP_DIR="/opt/rsc-maclab"
PYTHON="$APP_DIR/.venv/bin/python"

export PYTHONPATH="$APP_DIR${PYTHONPATH:+:$PYTHONPATH}"

STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/rsc-maclab"
LOG="$STATE_DIR/rsc-maclab.log"

show_help() {
    echo "RSC MacLab"
    echo
    echo "Uso:"
    echo "  rsc-maclab start"
    echo "  rsc-maclab status"
    echo "  rsc-maclab version"
}

case "${1:-}" in

    start)
        mkdir -p "$STATE_DIR"

        cd "$APP_DIR"

        nohup "$PYTHON" \
            -m rsc_maclab.gui.main \
            >>"$LOG" 2>&1 &

        PID=$!

        echo \
            "RSC MacLab iniciado en segundo plano (PID: $PID)"

        exit 0
        ;;

    status)
        if pgrep -f \
            "/opt/rsc-maclab/.venv/bin/python -m rsc_maclab.gui.main" \
            >/dev/null 2>&1
        then
            echo "RSC MacLab está en ejecución"
        else
            echo "RSC MacLab no está en ejecución"
        fi
        ;;

    version)
        cd "$APP_DIR"

        "$PYTHON" - <<'PY'
from rsc_maclab.version import VERSION

print(
    f"rsc-maclab {VERSION}"
)
PY
        ;;

    -h|--help|help|"")
        show_help
        ;;

    *)
        echo "ERROR: comando no reconocido: $1"
        echo
        show_help
        exit 2
        ;;

esac
LAUNCHER

chmod 755 \
    "$BIN_DIR/rsc-maclab"

echo
echo "===== DESKTOP ENTRY ====="

cat > "$DESKTOP_DIR/rsc-maclab.desktop" <<'DESKTOP'
[Desktop Entry]
Version=1.0
Type=Application
Name=RSC MacLab
GenericName=MAC Address Laboratory
Comment=Network Identity & MAC Laboratory
Exec=rsc-maclab start
Icon=rsc-maclab
Terminal=false
Categories=Network;System;Utility;
Keywords=MAC;Network;Identity;OUI;RSC;MacLab;
StartupNotify=true
StartupWMClass=RSC MacLab
DESKTOP

chmod 644 \
    "$DESKTOP_DIR/rsc-maclab.desktop"

echo
echo "===== ICONO ====="

cp \
    "$PROJECT_DIR/rsc_maclab/assets/rsc-maclab.png" \
    "$ICON_DIR/rsc-maclab.png"

chmod 644 \
    "$ICON_DIR/rsc-maclab.png"

echo
echo "===== CONTROL ====="

cat > "$DEBIAN_DIR/control" <<EOF
Package: rsc-maclab
Version: $VERSION
Section: net
Priority: optional
Architecture: $ARCH
Maintainer: Eddy Infante M
Depends: python3, python3-venv, ethtool, pkexec, libxcb-cursor0
Description: RSC MacLab - Network Identity & MAC Laboratory
 Herramienta educativa para análisis, generación y modificación
 controlada de direcciones MAC en Linux. Incluye análisis OUI,
 identificación de fabricante, MAC permanente, generación de
 identidades y motor nativo propio.
EOF

chmod 644 \
    "$DEBIAN_DIR/control"

echo
echo "===== POSTINST ====="

cat > "$DEBIAN_DIR/postinst" <<'POSTINST'
#!/bin/bash

set -e

APP_DIR="/opt/rsc-maclab"
VENV="$APP_DIR/.venv"
WHEEL_DIR="$APP_DIR/wheels"

echo "Configurando entorno Python de RSC MacLab..."

if [ ! -x /usr/bin/python3 ]; then
    echo "ERROR: Python 3 no está disponible."
    exit 1
fi

if [ ! -d "$WHEEL_DIR" ]; then
    echo "ERROR: no se encontraron las dependencias de RSC MacLab."
    exit 1
fi

rm -rf "$VENV"

/usr/bin/python3 -m venv "$VENV"

"$VENV/bin/python" \
    -m pip install \
    --no-index \
    --find-links="$WHEEL_DIR" \
    "PySide6==6.11.2" \
    "psutil==7.2.2"

if command -v update-desktop-database \
    >/dev/null 2>&1
then
    update-desktop-database \
        /usr/share/applications \
        >/dev/null 2>&1 || true
fi

if command -v gtk-update-icon-cache \
    >/dev/null 2>&1
then
    gtk-update-icon-cache \
        -f \
        /usr/share/icons/hicolor \
        >/dev/null 2>&1 || true
fi

echo "RSC MacLab configurado con:"
"$VENV/bin/python" --version

exit 0
POSTINST

chmod 755 \
    "$DEBIAN_DIR/postinst"

echo
echo "===== POSTRM ====="

cat > "$DEBIAN_DIR/postrm" <<'POSTRM'
#!/bin/bash

set -e

if command -v update-desktop-database \
    >/dev/null 2>&1
then
    update-desktop-database \
        /usr/share/applications \
        >/dev/null 2>&1 || true
fi

if command -v gtk-update-icon-cache \
    >/dev/null 2>&1
then
    gtk-update-icon-cache \
        -f \
        /usr/share/icons/hicolor \
        >/dev/null 2>&1 || true
fi

exit 0
POSTRM

chmod 755 \
    "$DEBIAN_DIR/postrm"

echo
echo "===== PERMISOS ====="

find "$PACKAGE_ROOT" \
    -type d \
    -exec chmod 755 {} \;

find "$APP_DIR/rsc_maclab" \
    -type f \
    -name '*.py' \
    -exec chmod 644 {} \;

find "$APP_DIR/rsc_maclab/assets" \
    -type f \
    -exec chmod 644 {} \;

chmod 755 \
    "$APP_DIR/native/rsc-maclab-helper"

chmod 755 \
    "$BIN_DIR/rsc-maclab"

chmod 644 \
    "$DESKTOP_DIR/rsc-maclab.desktop" \
    "$ICON_DIR/rsc-maclab.png"

echo
echo "===== CONSTRUYENDO DEB ====="

DEB_FILE="$DIST_DIR/${APP}_${VERSION}_${ARCH}.deb"

rm -f "$DEB_FILE"

dpkg-deb \
    --root-owner-group \
    --build \
    "$PACKAGE_ROOT" \
    "$DEB_FILE"

echo
echo "===== SHA-256 ====="

sha256sum \
    "$DEB_FILE" \
    > "$DEB_FILE.sha256"

echo
echo "============================================"
echo "OK - RSC MACLAB DEB CREADO"
echo "============================================"

ls -lh \
    "$DEB_FILE" \
    "$DEB_FILE.sha256"

echo
echo "===== INFORMACIÓN DEL PAQUETE ====="

dpkg-deb \
    -I \
    "$DEB_FILE" | \
    sed -n '/Package:/,/Description:/p'

echo
echo "===== CONTENIDO PRINCIPAL ====="

dpkg-deb \
    -c \
    "$DEB_FILE" | \
    grep -E \
    'rsc-maclab-helper|rsc-maclab.desktop|/usr/bin/rsc-maclab|rsc-maclab.png|gui/main.py'

echo
echo "===== VERIFICACIÓN SHA-256 ====="

cd "$DIST_DIR"

sha256sum \
    -c \
    "$(basename "$DEB_FILE").sha256"

echo
echo "============================================"
echo "RSC MACLAB 0.1.0 LISTO PARA INSTALAR"
echo "============================================"
