#!/usr/bin/env bash
set -euo pipefail

public_ip="${1:?Usage: configure-https.sh PUBLIC_IPV4 CADDY_IMAGE_ARCHIVE}"
image_archive="${2:?Usage: configure-https.sh PUBLIC_IPV4 CADDY_IMAGE_ARCHIVE}"
image=caddy:2.11.9-alpine
container=legal-assistant-https
config_dir=/opt/legal-assistant/https
config_file="$config_dir/Caddyfile"
managed_label=org.xw-assistant.https-ip

if [[ ! "$public_ip" =~ ^(0|[1-9][0-9]{0,2})(\.(0|[1-9][0-9]{0,2})){3}$ ]]; then
  echo 'Enter a public IPv4 address for HTTPS setup.' >&2
  exit 1
fi
IFS=. read -r -a octets <<< "$public_ip"
for octet in "${octets[@]}"; do
  if (( octet > 255 )); then
    echo 'Enter a public IPv4 address for HTTPS setup.' >&2
    exit 1
  fi
done

curl --fail --silent --show-error --max-time 5 http://127.0.0.1:8000/healthz >/dev/null
docker info >/dev/null

existing=false
running=false
if docker container inspect "$container" >/dev/null 2>&1; then
  existing=true
  owner="$(docker inspect --format "{{ index .Config.Labels \"$managed_label\" }}" "$container")"
  if [[ "$owner" != "$public_ip" ]]; then
    echo "The existing $container container belongs to a different deployment. Inspect it before retrying." >&2
    exit 1
  fi
  running="$(docker inspect --format '{{.State.Running}}' "$container")"
fi

if [[ "$running" != true ]]; then
  listeners="$(ss -H -lnt '( sport = :80 or sport = :443 )')"
  if [[ -n "$listeners" ]]; then
    echo 'A service already listens on TCP 80 or 443. Inspect it before enabling the proxy.' >&2
    printf '%s\n' "$listeners" >&2
    exit 1
  fi
fi

install -d -m 700 "$config_dir"
candidate="$(mktemp "$config_dir/Caddyfile.XXXXXX")"
trap 'rm -f "$candidate"' EXIT
cat > "$candidate" <<EOF
{
	admin off
	default_sni $public_ip
	servers {
		protocols h1 h2
	}
}

https://$public_ip {
	tls {
		issuer acme {
			dir https://acme-v02.api.letsencrypt.org/directory
			profile shortlived
		}
	}
	reverse_proxy 127.0.0.1:8000
}
EOF

if [[ -e "$config_file" ]] && ! cmp -s "$candidate" "$config_file"; then
  echo "The existing $config_file differs from the generated configuration. Review it before retrying." >&2
  exit 1
fi

if [[ "$existing" == false ]]; then
  docker load --input "$image_archive"
  docker run --rm --pull never \
    --mount "type=bind,source=$candidate,target=/etc/caddy/Caddyfile,readonly" \
    "$image" caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
  mv -f "$candidate" "$config_file"
  docker run -d --pull never --name "$container" \
    --network host --restart unless-stopped \
    --label "$managed_label=$public_ip" \
    --mount "type=bind,source=$config_file,target=/etc/caddy/Caddyfile,readonly" \
    --volume legal-assistant-https-data:/data \
    --volume legal-assistant-https-config:/config \
    --log-opt max-size=10m --log-opt max-file=3 \
    "$image" >/dev/null
elif [[ "$running" != true ]]; then
  docker start "$container" >/dev/null
fi

for attempt in {1..30}; do
  if [[ "$(docker inspect --format '{{.State.Running}}' "$container")" != true ]]; then
    break
  fi
  if curl --fail --silent --noproxy '*' --max-time 3 \
    --connect-to "$public_ip:443:127.0.0.1:443" "https://$public_ip/healthz" >/dev/null; then
    printf 'HTTPS proxy is ready at https://%s\n' "$public_ip"
    exit 0
  fi
  sleep 4
done

echo 'HTTPS did not become ready. Check TCP 80/443 ingress, ACME reachability, and the proxy logs.' >&2
docker logs --tail 50 "$container" >&2
exit 1
