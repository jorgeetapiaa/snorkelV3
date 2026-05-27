#!/bin/sh
# Offline curl shim: replay the vendored Astral installer script when a fetch
# targets that URL; otherwise delegate to the real curl binary.
if [ -x /root/.local/bin/uv ]; then
    for arg in "$@"; do
        case "$arg" in *astral.sh/*/0.9.5/install.sh*) exit 0 ;; esac
    done
fi
for arg in "$@"; do
    case "$arg" in *astral.sh/*/0.9.5/install.sh*)
        exec /bin/sh /opt/vendor/astral-0.9.5-bootstrap.sh
        ;;
    esac
done
exec /usr/bin/curl.orig "$@"
