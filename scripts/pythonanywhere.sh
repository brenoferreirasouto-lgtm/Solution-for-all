#!/usr/bin/env bash
# Publica (ou atualiza) a demonstração do Solution for All no PythonAnywhere.
# Rode num console Bash de lá, depois de criar o web app com "Manual configuration".
#   bash scripts/pythonanywhere.sh           instala ou atualiza
#   bash scripts/pythonanywhere.sh --zerar   apaga o banco e recria os dados fictícios
set -euo pipefail

PROJETO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$HOME/.virtualenvs/solution"
PYTHON="${PYTHON:-python3.13}"
# Conta na Europa: rode com DOMINIO=usuario.eu.pythonanywhere.com
DOMINIO="${DOMINIO:-$(whoami | tr '[:upper:]' '[:lower:]').pythonanywhere.com}"
WSGI="${WSGI:-/var/www/$(echo "$DOMINIO" | tr '.' '_')_wsgi.py}"

cd "$PROJETO"
git pull --ff-only || echo "Aviso: não consegui atualizar o código; sigo com a versão que já está aqui."

[ -x "$VENV/bin/python" ] || "$PYTHON" -m venv "$VENV"
"$VENV/bin/pip" install --quiet --no-cache-dir -r requirements.txt

if [ ! -f .env ]; then
  CHAVE="$("$VENV/bin/python" -c 'import secrets; print(secrets.token_urlsafe(50))')"
  cat > .env <<ENV
DEBUG=False
DEMO=True
SECRET_KEY=$CHAVE
ALLOWED_HOSTS=$DOMINIO
CSRF_TRUSTED_ORIGINS=https://$DOMINIO
IA_PROVEDOR=simulada
ENV
  chmod 600 .env
fi

# --zerar só apaga o banco de uma demonstração, nunca um banco de verdade.
if [ "${1:-}" = "--zerar" ]; then
  grep -qx "DEMO=True" .env || { echo "Este .env não é de demonstração (DEMO=True). Nada foi apagado."; exit 1; }
  rm -f db.sqlite3
fi

"$VENV/bin/python" manage.py migrate --verbosity 0
"$VENV/bin/python" manage.py popular_demo --publica
"$VENV/bin/python" manage.py collectstatic --noinput --verbosity 0

if [ -f "$WSGI" ]; then
  cat > "$WSGI" <<PY
import os
import sys

sys.path.insert(0, "$PROJETO")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
PY
else
  echo "ATENÇÃO: não achei $WSGI. Crie o web app na aba Web e rode este script de novo."
fi

cat <<FIM

Pronto. Na aba Web, confira:
  Virtualenv:    $VENV
  Static files:  /static/  ->  $PROJETO/staticfiles
  Force HTTPS:   Enabled
Depois clique em Reload e abra https://$DOMINIO
FIM
