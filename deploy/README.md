# AWS Deployment Manifest (Dashboard)

This folder provides a minimal AWS ECS/Fargate manifest you can use to host the dashboard.

## Files

- `ecs-task-definition.json`: ECS task definition manifest for `biodiversity-dashboard`.

## Prereqs

- AWS CLI configured
- ECR repository named `biodiversity-dashboard`
- Existing ECS cluster and security group/subnet
- CloudWatch Logs and IAM roles:
  - `ecsTaskExecutionRole`
  - `biodiversity-dashboard-task-role`

## Quick commands

```bash
# 1) Build and push dashboard image
docker build -t biodiversity-dashboard ./dashboard
docker tag biodiversity-dashboard:latest <AWS_ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com/biodiversity-dashboard:latest
docker push <AWS_ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com/biodiversity-dashboard:latest

# 2) Fill placeholders in deploy/ecs-task-definition.json
#    <ACCOUNT_ID>, <AWS_REGION>, <BUCKET_NAME>

# 3) Register task definition
aws ecs register-task-definition --cli-input-json file://deploy/ecs-task-definition.json
```

Then create or update your ECS service using the returned `taskDefinitionArn`.

```bash
aws ecs update-service \
  --cluster <CLUSTER_NAME> \
  --service <SERVICE_NAME> \
  --task-definition <TASK_DEFINITION_ARN> \
  --force-new-deployment
```

## Snapshot source options

- Preferred: keep this manifest as-is and set `DASHBOARD_DATA_URI` to an S3 object.
- Alternative: package a static file in image and point to `/app/dashboard/data/...`.
