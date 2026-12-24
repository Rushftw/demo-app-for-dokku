# The demo app on Kubernetes (k3s)

```
                                        ┌─> app pod 1 ─┐  writes ──> demo-db primary
browser ─> Traefik (Ingress) ─> Service ┼─> app pod 2 ─┤                   │ copies itself
                                        └─> app pod 3 ─┘  reads ───> demo-db replica
```

| Requirement | How it is done |
|---|---|
| k3s | One Ubuntu VM with k3s v1.36 |
| cnpg: a primary and a replica | `Cluster` with 2 instances in `templates/database.yaml` |
| helm | The chart in `demo-app/`, and the cnpg operator is a Helm chart too |
| Multiple app instances | 3 replicas in `templates/app.yaml` |

`/` writes a visit to the primary and shows which pod answered.
`/stats` reads from the replica and shows how many visits each pod handled.

## Run it

In a fresh Ubuntu 24.04 machine (2 CPUs, 3 GB of memory):

```bash
# 1. Tools: Docker (to build the image), k3s and Helm
sudo apt update && sudo apt install -y docker.io git
curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION=v1.36.8+k3s1 sh -s - --write-kubeconfig-mode 644
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-4 | bash -s -- --version v4.3.3
echo 'export KUBECONFIG=/etc/rancher/k3s/k3s.yaml' >> ~/.bashrc && source ~/.bashrc

# 2. Get the code, build the image and hand it to k3s
git clone -b kubernetes https://github.com/Rushftw/demo-app-for-dokku.git
cd demo-app-for-dokku
sudo docker build -t demo-app:1.0 .
sudo docker save demo-app:1.0 | sudo k3s ctr images import -

# 3. Install the cnpg operator, then the app with its database
helm install cnpg oci://ghcr.io/cloudnative-pg/charts/cloudnative-pg --version 0.30.0 \
  --namespace cnpg-system --create-namespace --wait
helm install demo k8s/demo-app

# 4. Watch it start (Ctrl+C to stop watching)
kubectl get pods -w
```

Then open `http://<address of the VM>/`.

## Try it

```bash
kubectl get cluster                                       # which database is the primary
helm upgrade demo k8s/demo-app --set app.replicas=5       # 5 copies of the app instead of 3
kubectl delete pod <name of the primary>                  # the replica takes over
helm uninstall demo                                       # remove the app and its database
```

## What each file does

| File | Job |
|---|---|
| `demo-app/Chart.yaml` | Name and version of the Helm chart |
| `demo-app/values.yaml` | The settings: number of app copies, number of databases |
| `demo-app/templates/app.yaml` | The app pods, the Service in front of them and the Ingress |
| `demo-app/templates/database.yaml` | The PostgreSQL primary and replica (cnpg) |
| `../src/services/postgres_service.py` | The app's code for writing to the primary and reading from the replica |
