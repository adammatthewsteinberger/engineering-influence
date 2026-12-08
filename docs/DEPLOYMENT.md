# Deploying on Kubernetes

The Helm chart in `deploy/helm/engineering-influence/` runs the API, the worker and the schema migration. Postgres and
RabbitMQ come from the cluster or an operator, or the chart can run them in-cluster (`postgres.enabled`,
`rabbitmq.enabled`). Either way the chart reads their URLs from one Secret. The objects below are the core ones; the
optional ones are listed after the table.

## What the chart creates

| Object | Purpose |
|---|---|
| `ServiceAccount` | The pods' identity. The API token is not mounted into any pod. |
| `ConfigMap` | Non-secret settings: every key under `config:` in the values (by default `EI_HOST`, `EI_PORT`, `EI_QUEUE_NAME`), plus the S3 settings when `artifactStore.kind=s3` and `EI_OTLP_ENDPOINT` when tracing or the collector is on. |
| `Service` | Cluster-internal access to the API on port 8000. |
| `Deployment` (API) | `ei serve api`, with liveness on `/health/live` and readiness on `/health/ready`. |
| `Deployment` (worker) | `ei serve worker`, which runs the book stages. |
| `Job` (migration) | `ei db upgrade`, run as a Helm hook: before each install and upgrade, or after them when `postgres.enabled` is on, since the in-cluster database is created by the same install (the Job then waits for its port). |

Every app pod (the API, the worker and the migration Job) runs as a non-root user with a read-only root filesystem, all
capabilities dropped and `/tmp` on an `emptyDir`. The optional in-cluster Postgres and RabbitMQ run as non-root with every
capability dropped, but their root filesystems are writable.

Optional objects, each behind its own value: the in-cluster Postgres and RabbitMQ (`postgres.enabled`, `rabbitmq.enabled`);
SeaweedFS for run files (`seaweedfs.enabled`, with its NetworkPolicy and bucket Job); OpenBao and the External Secrets
objects that copy its values into `existingSecret` (`openbao.enabled`); Prometheus, Grafana and the Loki and Alloy log
stack (`observability.enabled`, `logs.enabled`), with NetworkPolicies on Prometheus and Loki; Tempo for traces
(`tracing.enabled`, with its NetworkPolicy); a HorizontalPodAutoscaler for the API (`autoscaling.api.enabled`); and a
KEDA `ScaledObject` for the worker (`autoscaling.keda.enabled`); a NetworkPolicy for the API and the worker
(`networkPolicy.enabled`), which lets the API accept traffic only from the namespaces in `networkPolicy.apiIngressFrom` and
the worker accept none, with DNS and the egress in `networkPolicy.egress` added; and a PodDisruptionBudget for each of them
(`podDisruptionBudget.enabled`), allowing one pod down at a time. Both policy objects are off by default, because a policy
that is too narrow stops the app. An Ingress for the API (`ingress.enabled`, off by default, with `ingress.host` required). Without TLS it serves plain HTTP, which sends the API keys unencrypted, so turn it on with `ingress.tls` only once you have a certificate, supplied in a Secret named by `ingress.tlsSecretName`. The chart has no CronJob yet.

## OpenTelemetry collector and CloudNativePG

`otelCollector.enabled` deploys an OpenTelemetry collector between the API and its trace backend, and points the app's
`EI_OTLP_ENDPOINT` at it. It forwards traces to `otelCollector.exporter.endpoint`, or to Tempo when `tracing.enabled` is on
and no endpoint is given. The chart refuses to render with the collector on and nowhere to send traces.

CloudNativePG runs PostgreSQL outside the chart. `deploy/cnpg/cluster.yaml` is the sample Cluster. Its operator and the
Cluster must exist before the first sync, because the migration is a PreSync hook and cannot wait for a database that
the same sync creates. Copy the connection string CloudNativePG writes to the secret `ei-postgres-app` (key `uri`) into
OpenBao as `EI_DATABASE_URL`, and the External Secrets Operator copies it into `ei-secrets`.

## The Secret

Create the Secret before installing. It must hold:

- `EI_DATABASE_URL`: a SQLAlchemy URL, for example `postgresql+psycopg://user:pw@postgres:5432/ei`
- `EI_RABBITMQ_URL`: for example `amqp://user:pw@rabbitmq:5672/`
- `EI_API_KEYS`: comma-separated keys, each at least 24 characters
- with `artifactStore.kind=s3`: `EI_S3_ACCESS_KEY_ID` and `EI_S3_SECRET_ACCESS_KEY`
- with `observability.enabled`: the key the API accepts on `/metrics` (`EI_METRICS_API_KEY`, or the name in
  `observability.metricsApiKeyName`)

- every key `extraSecretKeys` lists: a model key, a search key, `EI_WEBHOOK_SECRET` (for example
  `--set 'extraSecretKeys={EI_OPENROUTER_API_KEY,BRAVE_SEARCH_API_KEY}'`)

The pods read only these keys of the Secret, each by name: the chart has no `envFrom` for it, so a key you put there and
do not list in `extraSecretKeys` never reaches a pod. A listed key that is not an environment variable name, or one the
chart sets already, is refused when the chart renders. With `openbao.enabled`, add the key to `openbao.keys` as well, so
the operator copies it into the Secret. Do not put a secret in `config:`, which becomes a plain ConfigMap.

```bash
kubectl create secret generic ei-secrets \
  --from-literal=EI_DATABASE_URL='postgresql+psycopg://user:pw@postgres:5432/ei' \
  --from-literal=EI_RABBITMQ_URL='amqp://user:pw@rabbitmq:5672/' \
  --from-literal=EI_API_KEYS='<your-api-key-of-at-least-24-characters>'
```

## Install

```bash
helm install ei deploy/helm/engineering-influence \
  --set existingSecret=ei-secrets \
  --set image.repository=registry.example.com/engineering-influence
```

`image.repository` defaults to the project's GHCR image, `ghcr.io/adammatthewsteinberger/engineering-influence`, and
`image.tag` to `"0.1.0"` in `values.yaml`; there is no fallback to the chart's `appVersion`. Set `image.tag` to the
release you mean to run (the release workflow publishes `<version>` and `<version>-tex`, for example `1.0.2` and
`1.0.2-tex`), and `image.repository` to your own registry if you push the image there.

To build books, the worker needs the TeX image, so set `worker.image.tag` to a `worker-tex` build (see
[WORKER_IMAGE.md](WORKER_IMAGE.md)). The slim worker writes every chapter but fails at `build`.

The chart never sets `EI_STAGE_EXECUTOR`, so the worker uses its default, `local`: a model served at `127.0.0.1`, which
inside the pod is the pod itself, where nothing listens, so a run fails when its first stage calls the model (the worker
starts without contacting it). For a trial with no model, add `--set config.EI_STAGE_EXECUTOR=deterministic`, which writes
placeholder stages at no cost. A local model elsewhere needs `config.EI_LOCAL_URL` (and `config.EI_SEARXNG_URL` for the
research stage) set to addresses the pod can reach. The chart mounts no volume for profile, catalog or lock
files, so `EI_STAGE_EXECUTOR=model` cannot be used from it as it stands, and its key could not reach the pod anyway (see
[The Secret](#the-secret)).

A worker never receives an album run. The REST API, the SDK, the MCP and ACP servers and `ei run create` refuse every
album brief with `RUN_KIND_UNSUPPORTED`; only `ei book create`, which runs every stage in its own process, starts one.

## Checks

```bash
helm lint deploy/helm/engineering-influence --set existingSecret=ei-secrets
helm template ei deploy/helm/engineering-influence --set existingSecret=ei-secrets
```

The chart's version is `0.1.0`. It is versioned separately from the package, whose `__version__` is `1.0.3`.

CI runs these checks on every push and pull request that changes more than docs (the `kubernetes` job in
`.github/workflows/ci.yml` is skipped when only `docs/`, Markdown files or `changelog.d/` change): `helm lint` and a
`kubeconform` validation of the render, once with the defaults and once with most optional objects on; `kubectl
kustomize` plus the same validation for the `dev` and `prod` overlays; and a Trivy scan of the runtime image that fails
on fixable HIGH and CRITICAL findings. The second render turns on OpenBao, Postgres, RabbitMQ, the observability, log and
tracing stacks, SeaweedFS with `artifactStore.kind=s3`, and both autoscalers. It leaves `otelCollector`, `ingress`,
`networkPolicy` and `podDisruptionBudget` off, so CI does not render those. The `worker-tex` and `worker-music` images
are not scanned. `kubeconform` skips the CRDs it has no schema for (External Secrets, KEDA), so a typo in those objects is not
caught by CI; check them with `kubectl apply --dry-run=server` against a cluster that has the CRDs.

## Object storage

By default a run's files stay in Postgres. To keep them in a bucket, set `artifactStore.kind=s3`:

- **Your own S3 service** (AWS S3, or another S3-compatible service): set `artifactStore.bucket`, `artifactStore.region`
  and, for a non-AWS service, `artifactStore.endpointUrl`. The bucket must already exist.
- **SeaweedFS in the namespace**: also set `seaweedfs.enabled=true`. The chart runs one SeaweedFS replica with a
  `seaweedfs.storage` volume, and a post-install Job creates the bucket. The endpoint is then the in-cluster service.
  This is a single replica with one volume: it is not highly available, so use an external service for production.

The S3 credentials are two keys of the same Secret, `EI_S3_ACCESS_KEY_ID` and `EI_S3_SECRET_ACCESS_KEY`, read by the
API, the worker and SeaweedFS's identity file. The image tags in `values.yaml` (`chrislusf/seaweedfs`, `curlimages/curl`)
are pinned to versions you should check against your registry before production. `busybox:1.37` (the SeaweedFS and
migration init containers) is fixed in the templates, not in `values.yaml`, so changing it means editing the chart.

```bash
helm install ei deploy/helm/engineering-influence \
  --set existingSecret=ei-secrets \
  --set artifactStore.kind=s3 \
  --set seaweedfs.enabled=true
```

SeaweedFS's master, volume and filer ports have no authentication, so the chart adds a NetworkPolicy that lets only the API, the worker and the bucket Job reach its S3 port. It takes effect only on a cluster whose network plugin enforces NetworkPolicy; check your plugin before relying on it.

The command-line book commands and the MCP server still read the database, as the configuration page says.

## Secrets from OpenBao

`openbao.enabled=true` syncs the app's values from OpenBao into `existingSecret`, through the External Secrets Operator
(which must be installed, with its CRDs). `openbao.devMode=true` (the default) deploys one in-memory OpenBao with a root
token from `openbao.bootstrapTokenSecret`: a local cluster only, and its data does not survive a restart. In production,
set `openbao.devMode=false` and `openbao.server` to an OpenBao you run; the chart then deploys no OpenBao and refuses to
render without a server. Outside dev, the SecretStore must authenticate with `openbao.auth: kubernetes`, and the chart refuses to render with the
token. Dev, staging and prod all set it: the operator then logs in as the chart's ServiceAccount through the OpenBao kubernetes auth
mount `openbao.kubernetes.mountPath` and role `openbao.kubernetes.role`. The platform configures that mount and role in OpenBao,
binding the role to the `ei-engineering-influence` ServiceAccount in the app's namespace. No root token is stored in the cluster.

### Setting up the kubernetes auth

This is the sequence the platform runs for an OpenBao the chart does not deploy, verified on minikube with OpenBao 2.1.0.
The OpenBao pod must check the app's tokens, so it needs a reviewer: a ServiceAccount with the `system:auth-delegator`
role and a token. The chart deploys OpenBao with no service-account token mounted, so the reviewer is a separate account.

```bash
kubectl -n ei create serviceaccount ei-openbao-reviewer
kubectl create clusterrolebinding ei-openbao-reviewer --clusterrole=system:auth-delegator \
  --serviceaccount=ei:ei-openbao-reviewer
kubectl -n ei apply -f - <<'YAML'
apiVersion: v1
kind: Secret
metadata:
  name: ei-openbao-reviewer-token
  annotations:
    kubernetes.io/service-account.name: ei-openbao-reviewer
type: kubernetes.io/service-account-token
YAML
```

The reviewer token is long-lived: rotate it. Then, with the OpenBao root token in the pod's environment, enable the
mount and write the configuration. The configuration goes in on standard input, so the token and the CA stay out of
command arguments and shell history:

```bash
kubectl -n ei exec deploy/ei-engineering-influence-openbao -- sh -c 'BAO_ADDR=http://127.0.0.1:8200 \
  BAO_TOKEN="$EI_OPENBAO_ROOT_TOKEN" bao auth enable -path=kubernetes kubernetes'
# Write {"kubernetes_host", "token_reviewer_jwt", "kubernetes_ca_cert", "disable_local_ca_jwt": true} to a private file,
# then pipe it in:  kubectl -n ei exec -i deploy/ei-engineering-influence-openbao -- sh -c 'cat > /tmp/cfg.json && bao write auth/kubernetes/config @/tmp/cfg.json'
```

The policy grants read on the app's values only. Save it as `ei-app.hcl` in the pod, then write it and bind the role to
the app's ServiceAccount:

```hcl
path "secret/data/ei" {
  capabilities = ["read"]
}
```

```bash
bao policy write ei-app ei-app.hcl
bao write auth/kubernetes/role/engineering-influence bound_service_account_names=ei-engineering-influence \
  bound_service_account_namespaces=ei policies=ei-app ttl=1h
```

Check the whole path with a token for the app's ServiceAccount: exchange it at `auth/kubernetes/login` for a client
token, then read `secret/ei` with that token. Set `openbao.server` to the address the app reaches OpenBao at: inside
the cluster that is `http://<release>-engineering-influence-openbao.<namespace>.svc:8200` for the chart's OpenBao. The
dev, staging and prod values files still leave `openbao.server` empty, because their OpenBao addresses are not in this repository.

## Autoscaling

- **The API** scales on CPU with a `HorizontalPodAutoscaler` when `autoscaling.api.enabled=true` (2 to 10 replicas at 70% CPU by default).
- **The worker** scales on its queue depth with KEDA when `autoscaling.keda.enabled=true`. KEDA must already be installed
  in the cluster; the chart creates a `ScaledObject` and a `TriggerAuthentication` that reads `EI_RABBITMQ_URL` from the Secret.
  The worker adds a replica for each `queueLengthPerReplica` (default 10) waiting messages. With KEDA on, the worker's
  `replicas` field is left to KEDA. Use `minReplicaCount: 0` in dev to let the worker scale to nothing, and `1` in production.

```bash
helm install ei deploy/helm/engineering-influence \
  --set existingSecret=ei-secrets \
  --set autoscaling.api.enabled=true \
  --set autoscaling.keda.enabled=true
```

The chart's KEDA objects are checked against the rendered YAML, not against a cluster's CRD schema; run `kubectl apply
--dry-run=server` against your cluster before relying on them.

## Tracing

`tracing.enabled=true` runs Tempo in the namespace and points the API and the worker at it. Each API request becomes a
span, from the FastAPI instrumentation, and each run phase becomes a `run_phase` span carrying its artifact type, so a slow
request or a slow phase can be found in Grafana's Tempo data source. The apps read one setting, `EI_OTLP_ENDPOINT`: the chart
sets it to Tempo's OTLP/HTTP receiver, `http://<release>-engineering-influence-tempo:4318`. With the setting empty, nothing
is exported.

Tempo keeps traces on its volume (`tracing.tempo.storage`, default `5Gi`) and runs as one replica, so it suits a local
cluster or a trial, not a production store. It has no authentication: its NetworkPolicy admits spans only from the API and
the worker, and queries only from Grafana. Grafana's Tempo data source appears only with `observability.enabled=true`.

```bash
helm upgrade --install ei deploy/helm/engineering-influence \
  --set existingSecret=ei-secrets \
  --set observability.enabled=true \
  --set tracing.enabled=true
```

## Kustomize

Clusters that do not use Helm can apply `deploy/kustomize/overlays/dev` or `overlays/prod`. The base is the chart's
default render, regenerated by `deploy/kustomize/render-base.sh`; a test fails if the committed base drifts from the chart.
Each overlay sets its namespace (`ei-dev` or `ei`), its replica counts and its image tag:

```bash
kubectl apply -k deploy/kustomize/overlays/prod
```

The base expects the `ei-secrets` Secret in the overlay's namespace. Both overlays name the project's GHCR image,
`ghcr.io/adammatthewsteinberger/engineering-influence`, with the tag `0.1.0`; change the overlay's `images` entry to the
release and registry you use.

## GitOps with Argo CD

`deploy/argocd/application.yaml` is an Argo CD `Application` that syncs the Helm chart in `deploy/helm/engineering-influence`,
with `values-dev.yaml`, from the `develop` branch of this repository into `ei-dev`. It prunes objects removed from git and
reverts changes made in the cluster (`selfHeal`), so git is the source of truth. Its namespace gets the
`policy.ei/restricted=true` label, which the Kyverno policies match. Install Argo CD (chart `argo-cd` 10.19.1, Argo CD v3.6.3)
and the Application:

```bash
helm repo add argo https://argoproj.github.io/argo-helm
helm upgrade --install argocd argo/argo-cd --version 10.19.1 -n argocd --create-namespace --wait
kubectl apply -f deploy/argocd/project.yaml
kubectl apply -f deploy/argocd/application.yaml
```

The dev values put Postgres, OpenBao and the object store outside the chart, so they must exist before the first sync:

1. A Postgres for dev, reachable from `ei-dev`. Its address goes in the `EI_DATABASE_URL` key below. `values-dev.yaml`
   does not set `artifactStore.kind`, so run files stay in that Postgres; an S3-compatible store (and the `EI_S3_*`
   keys) is needed only if you add `artifactStore.kind=s3`.
2. An OpenBao you run, and its address in `openbao.server` in `values-dev.yaml`. The chart refuses to render without it.
   The Application shows a render error until that address is set.
3. The app's values stored once in that OpenBao's KV path `secret/ei`, under the keys in `openbao.keys` (the chart's
   `values.yaml` lists them). The External Secrets Operator copies them into `ei-secrets` in `ei-dev`.

The sync then runs the chart's hooks in Argo CD's `PreSync` phase, in this order: the SecretStore and the ExternalSecret
(weight -10, so `ei-secrets` exists), then the migration Job (weight -5), and only then the Deployments. The migration
runs before the new pods start. `secretsAsPreSync` in `values-dev.yaml` turns the ExternalSecret into a hook; without
it, the chart creates the ExternalSecret as an ordinary resource, as the minikube install expects.

The Application runs in the `engineering-influence` AppProject (`deploy/argocd/project.yaml`), which bounds it: it may
sync only this repository, deploy only into `ei-dev`, create no cluster-scoped objects, and create only the seven kinds the
dev render makes (ConfigMap, Service, ServiceAccount, Deployment, Job, and the External Secrets SecretStore and
ExternalSecret). If the chart gains a kind, add it to the project's `namespaceResourceWhitelist` first, or the sync fails.
Because the sync is automated, `develop` should require reviewed pull requests, since a merge there reaches the cluster.

The `ei-secrets` Secret is created by the External Secrets Operator from OpenBao, never from git. The image is the release
tag `0.1.0rc2` in `values-dev.yaml`, which the registry must allow the cluster to pull. The Kustomize overlays under
`deploy/kustomize/overlays` remain for clusters that do not use Helm; the dev Application no longer syncs them.

## Signed images and admission policies

A release publishes two images to GHCR, the runtime image (`<version>`) and the TeX worker (`<version>-tex`), and the
release workflow signs each by digest with cosign, keyless, under the workflow's own GitHub identity, and attaches build
provenance. No key is stored. The `worker-music` image is not published.

`deploy/kyverno/policies.yaml` holds Kyverno policies for namespaces labelled `policy.ei/restricted=true`. Two deny: a pod
that is not non-root or has a privileged container, and an app pod (the API, the worker or the migration) with a container
or init container that has no memory limit. Two only audit: any container without a memory limit, and an app image from
`ghcr.io/adammatthewsteinberger/engineering-influence` that the release workflow on `main` did not sign. The signature
check reports an unsigned image; it does not refuse it yet. It needs a Kyverno that serves the `policies.kyverno.io/v1`
`ImageValidatingPolicy`.

## Not in this chart yet

The Loki, Prometheus and OpenBao pieces are not built as subcharts: the plan's subchart approach needs remote chart
downloads, which this chart does not yet pin.
