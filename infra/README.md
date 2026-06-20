# infra

Terraform for step 4. Makes the aws stuff for the lakehouse:

- one s3 bucket (no public, encrypted, old athena results get deleted after 7 days)
- a glue database
- an athena workgroup (engine v3, has a scan limit so queries dont cost much)
- an iam policy only for this bucket, this database and this workgroup
- a budget of 1 dollar, sends email at 0.50 and at 100% forecast

Silver and gold tables are not made here, dbt makes them later.

## how to run

```powershell
cd infra
cp terraform.tfvars.example terraform.tfvars
# edit terraform.tfvars and put your email

terraform init
terraform plan -out tfplan
terraform apply tfplan
```

when you are done:

```powershell
terraform destroy
```

## after apply

```powershell
terraform output
```

put the bucket, work_group and database into your .env.
