output "bucket" {
  value = aws_s3_bucket.lake.bucket
}

output "work_group" {
  value = aws_athena_workgroup.wg.name
}

output "database" {
  value = aws_glue_catalog_database.db.name
}

output "policy_arn" {
  value = aws_iam_policy.lake_policy.arn
}
