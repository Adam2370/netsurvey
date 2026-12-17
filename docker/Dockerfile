# Multi-arch (linux/amd64 + linux/arm64) image with every Phase-1 tool baked in.
# Build: docker buildx build --platform linux/amd64,linux/arm64 -t netsurvey -f docker/Dockerfile .
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
      arp-scan nmap fping avahi-utils nbtscan snmp lldpd tshark tcpdump \
      traceroute iproute2 usbutils \
      libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 libffi8 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir ".[all]"

# Host networking is required for L2 discovery: run with --net=host --privileged
ENTRYPOINT ["netsurvey"]
CMD ["doctor"]
