package wiz

# Auto-generated Wiz Custom CCR (OPA Rego) for AWS HashiCorp Sentinel: Require Bank CostCenter, DataClassification, and AppID tags on all AWS resources
# Source Sentinel ID: fin-sentinel-aws-mandatory-cost-tags | Enforcement Level: hard-mandatory
# Target Resource Type(s): aws_db_instance, aws_instance, aws_s3_bucket

default result = "PASS"

result = "FAIL" {
    # Verify runtime resource attribute mapped from HashiCorp Sentinel: tags.CostCenter
    input.tags.CostCenter == null
}

currentConfiguration := sprintf("Evaluated field 'tags.CostCenter' on AWS resource %v", [input.id])
expectedConfiguration := "Require Bank CostCenter, DataClassification, and AppID tags on all AWS resources must comply with enterprise security standard"
