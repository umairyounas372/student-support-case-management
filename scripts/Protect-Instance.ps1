param([Parameter(Mandatory=$true)][string]$InstancePath,
      [Parameter(Mandatory=$true)][string]$ServiceAccount)
$ErrorActionPreference = 'Stop'
$resolvedInstance = (Resolve-Path -LiteralPath $InstancePath).Path
if (!(Test-Path -LiteralPath (Join-Path $resolvedInstance 'identity.db')) -or
    !(Test-Path -LiteralPath (Join-Path $resolvedInstance 'cases.db'))) {
    throw 'Expected an explicit instance directory containing both databases.'
}
# Resolve the account before changing any ACL; avoid leaving an inaccessible directory.
$account = New-Object System.Security.Principal.NTAccount($ServiceAccount)
$sid = $account.Translate([System.Security.Principal.SecurityIdentifier])
$acl = Get-Acl -LiteralPath $resolvedInstance
$acl.SetAccessRuleProtection($true, $false)
foreach ($rule in @($acl.Access)) { $acl.RemoveAccessRuleSpecific($rule) }
foreach ($identity in @($sid.Value, 'S-1-5-18', 'S-1-5-32-544')) {
    $principal = New-Object System.Security.Principal.SecurityIdentifier($identity)
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        $principal, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
    $acl.AddAccessRule($rule)
}
Set-Acl -LiteralPath $resolvedInstance -AclObject $acl
Write-Output 'Instance directory ACL set. Inspect child ACLs and verify access under the service account.'
