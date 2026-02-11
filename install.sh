#!/bin/bash
# Installer for mediahelper — creates a global CLI wrapper

set -e

MEDIAHELPER_DIR="$HOME/.mediahelper"
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
WRAPPER_PATH="/usr/local/bin/mediahelper"

echo "[mediahelper] Installing..."

# Create ~/.mediahelper if needed
mkdir -p "$MEDIAHELPER_DIR"

# Symlink the project source into ~/.mediahelper
if [ -L "$MEDIAHELPER_DIR/src" ] || [ -d "$MEDIAHELPER_DIR/src" ]; then
    rm -f "$MEDIAHELPER_DIR/src"
fi
ln -s "$PROJECT_DIR/mediahelper" "$MEDIAHELPER_DIR/src"

# Create the wrapper script
cat > /tmp/mediahelper_wrapper << 'WRAPPER'
#!/bin/bash
# mediahelper — CLI agent for yt-dlp & ffmpeg

MEDIAHELPER_DIR="$HOME/.mediahelper"
VENV_PYTHON="$MEDIAHELPER_DIR/venv/bin/python"
SRC_DIR="$MEDIAHELPER_DIR/src"
PROJECT_DIR="$(dirname "$(readlink "$SRC_DIR")")"

# If venv exists, use its Python; otherwise use system Python
# (the app will create the venv on first run)
if [ -x "$VENV_PYTHON" ]; then
    PYTHON="$VENV_PYTHON"
else
    PYTHON="$(command -v python3)"
fi

if [ -z "$PYTHON" ]; then
    echo "[mediahelper] Error: Python 3 not found."
    exit 1
fi

# Run the package — add project root to PYTHONPATH so imports work
PYTHONPATH="$PROJECT_DIR:$PYTHONPATH" exec "$PYTHON" -m mediahelper "$@"
WRAPPER

# Install to /usr/local/bin (may need sudo)
if [ -w "/usr/local/bin" ]; then
    mv /tmp/mediahelper_wrapper "$WRAPPER_PATH"
    chmod +x "$WRAPPER_PATH"
else
    echo "[mediahelper] Need admin access to install to /usr/local/bin..."
    sudo mv /tmp/mediahelper_wrapper "$WRAPPER_PATH"
    sudo chmod +x "$WRAPPER_PATH"
fi

echo "[mediahelper] Installed! You can now run 'mediahelper' from anywhere."
echo "[mediahelper] Config: $MEDIAHELPER_DIR/config.yaml"
echo "[mediahelper] To uninstall: rm $WRAPPER_PATH && rm -rf $MEDIAHELPER_DIR"
