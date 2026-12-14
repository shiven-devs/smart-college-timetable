<#
.SYNOPSIS
  One-time setup of the local Kubernetes environment used by the Jenkins pipeline.

  * Starts a private Docker registry  -> localhost:5001  (stores every versioned image)
  * Creates a 2-node kind cluster     -> "timetable"     (control-plane + worker)
  * Lets the cluster pull from the registry (containerd hosts.toml + KEP-1755 ConfigMap)
  * Exports a kubeconfig for Jenkins  -> .secrets\kubeconfig-timetable.yaml

  Safe to re-run: every step checks whether it is already done.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File k8s\setup-local-cluster.ps1
#>
# 'Continue' because Windows PowerShell 5.1 turns harmless stderr from probe commands
# (e.g. "no such object") into terminating errors; failures are caught via exit codes.
$ErrorActionPreference = 'Continue'

$ClusterName  = 'timetable'
$RegName      = 'timetable-registry'
$RegPort      = 5001
$ProjectRoot  = Split-Path -Parent $PSScriptRoot
$KindConfig   = Join-Path $PSScriptRoot 'kind-cluster.yaml'
$SecretsDir   = Join-Path $ProjectRoot '.secrets'
$KubeconfigOut = Join-Path $SecretsDir 'kubeconfig-timetable.yaml'

function Invoke-Native([string]$Exe, [string[]]$Arguments) {
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe $($Arguments -join ' ') failed (exit $LASTEXITCODE)" }
}

# 1. Local registry ----------------------------------------------------------
$running = (docker inspect -f '{{.State.Running}}' $RegName 2>$null)
if ($running -ne 'true') {
    if ($running -eq 'false') { Invoke-Native docker @('start', $RegName) }
    else {
        Invoke-Native docker @('run', '-d', '--restart=always', '-p', "127.0.0.1:${RegPort}:5000",
                               '--network', 'bridge', '--name', $RegName, 'registry:2')
    }
    Write-Host "[ok] registry $RegName on localhost:$RegPort"
} else { Write-Host "[skip] registry $RegName already running" }

# 2. kind cluster ------------------------------------------------------------
$clusters = @(kind get clusters 2>$null)
if ($clusters -notcontains $ClusterName) {
    Invoke-Native kind @('create', 'cluster', '--config', $KindConfig, '--wait', '120s')
} else { Write-Host "[skip] kind cluster '$ClusterName' already exists" }

# 3. Teach every node that localhost:5001 means the registry container -------
$regDir = "/etc/containerd/certs.d/localhost:$RegPort"
# Written with printf inside the node: piping from PowerShell 5.1 would add a UTF-8 BOM
# and CRLF line endings, which containerd silently fails to parse.
$writeHosts = "mkdir -p '$regDir' && printf '[host.\`"http://${RegName}:5000\`"]\n' > '$regDir/hosts.toml'"
foreach ($node in (kind get nodes --name $ClusterName)) {
    Invoke-Native docker @('exec', $node, 'sh', '-c', $writeHosts)
}
Write-Host "[ok] containerd registry mirror configured on all nodes"

# 4. Put the registry on the kind network ------------------------------------
$networks = docker inspect -f '{{json .NetworkSettings.Networks}}' $RegName
if ($networks -notmatch '"kind"') { Invoke-Native docker @('network', 'connect', 'kind', $RegName) }

# 5. Advertise the registry inside the cluster (KEP-1755) ---------------------
$configMap = @"
apiVersion: v1
kind: ConfigMap
metadata:
  name: local-registry-hosting
  namespace: kube-public
data:
  localRegistryHosting.v1: |
    host: "localhost:$RegPort"
    help: "https://kind.sigs.k8s.io/docs/user/local-registry/"
"@
$configMap | kubectl --context "kind-$ClusterName" apply -f -
if ($LASTEXITCODE -ne 0) { throw 'applying local-registry-hosting ConfigMap failed' }

# 6. Kubeconfig for Jenkins (stored as a Jenkins "Secret file" credential) -----
New-Item -ItemType Directory -Force $SecretsDir | Out-Null
kind get kubeconfig --name $ClusterName | Set-Content -Encoding ascii $KubeconfigOut
Write-Host "[ok] kubeconfig written to $KubeconfigOut"

kubectl --context "kind-$ClusterName" get nodes -o wide
Write-Host "`nCluster ready. App URL after deploy: http://localhost:30501"
