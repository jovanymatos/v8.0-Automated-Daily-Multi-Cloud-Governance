package wiz

# Auto-scaffolded OPA Rego test stub for fin-sentinel-aws-mandatory-cost-tags
test_fin_sentinel_aws_mandatory_cost_tags_fails_when_missing_attribute {
    result == "FAIL" with input as {"id": "test-resource-1"}
}
