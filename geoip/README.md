# GeoIP data

`dbip-country-lite-2026-12.mmdb` is the free DB-IP Country Lite database,
licensed under Creative Commons Attribution 4.0 (CC-BY 4.0).

Attribution: IP Geolocation by DB-IP <https://db-ip.com>.

The file is bundled so the IP-based default language works on a fully offline
install. `install.sh` and `update.sh` refresh it when the host is online. A
MaxMind GeoLite2-Country database dropped into this directory also works; the
application auto-detects the first `*.mmdb` file, or honors `GEOIP_DB` in
`.env`.
