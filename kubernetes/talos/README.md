# Talos

Kubernetes cluster on [Talos Linux](https://docs.siderolabs.com/talos/), with Cilium as the network and WireGuard encryption for pod traffic between nodes.

## Usage

Start each machine from the Talos ISO. Then set the node IPs, the virtual IP and the install disk in `justfile` and `patches/control-plane.yaml`, and run:

```bash
just generate-secrets
just generate-config
just install-nodes
```

Wait a few minutes until `just bootstrap` stops answering `bootstrap is not available yet`. The nodes only become ready after Cilium is installed:

```bash
just bootstrap
just install-cilium
just check-health
```

`.generated/secrets.yaml` holds the keys of the cluster and isn't committed. Keep a safe copy.

## Change the config

```bash
just generate-config
just apply-config
```
