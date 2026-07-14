#!/bin/bash
set -e

echo "Building local/integration-gateway:latest with podman..."
podman build -t local/integration-gateway:latest .

echo "Loading the image into the k3s containerd registry..."
podman save local/integration-gateway:latest | sudo k3s ctr images import -
echo "Done!"
