#!/usr/bin/env bash
# Crée .env.prod avec des secrets aléatoires.   Usage : ./generate-env.sh https://mon-domaine
set -euo pipefail
cd "$(dirname "$0")"
url="${1:?Usage : ./generate-env.sh https://mon-domaine}"; url="${url%/}"
if [ -e .env.prod ]; then
  echo ".env.prod existe déjà : le remplacer rendrait les bases existantes inaccessibles." >&2; exit 1
fi
authority="${url#*://}"; host="${authority%%:*}"; port=80
[ "$authority" != "$host" ] && port="${authority##*:}"
# HTTPS : Caddy gère le certificat du domaine. HTTP : test local, limité à cette machine.
case "$url" in
  https://*) site="$host"; bind=0.0.0.0; https_port=443 ;;
  http://*)  site="http://:$port"; bind=127.0.0.1; https_port=8443 ;;
  *) echo "L'adresse doit commencer par https:// ou http://" >&2; exit 1 ;;
esac
secret() { openssl rand -hex 24; }
umask 077
{
  echo "PUBLIC_URL=$url"; echo "PUBLIC_HOST=$host"; echo "SITE_ADDRESS=$site"
  echo "BIND_ADDRESS=$bind"; echo "HTTP_PORT=$port"; echo "HTTPS_PORT=$https_port"
  echo "KEYCLOAK_ADMIN=admin"; echo "MINIO_ROOT_USER=sanad"
  for name in KEYCLOAK_ADMIN_PASSWORD KEYCLOAK_DB_PASSWORD SANAD_INTERNAL_CLIENT_SECRET MESSAGING_DB_PASSWORD \
      RESOURCES_DB_PASSWORD CONSULTATION_DB_PASSWORD ACCREDITATION_DB_PASSWORD AI_DB_PASSWORD RABBITMQ_PASSWORD \
      MINIO_ROOT_PASSWORD DOCUMENT_ENCRYPTION_SECRET; do echo "$name=$(secret)"; done
} > .env.prod
echo "Backend/Infrastructure/.env.prod créé pour $url (ne pas committer)."
