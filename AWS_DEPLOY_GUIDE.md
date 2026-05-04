# 🚀 AWS ECS/ECR Deployment Guide
## Multilingual Task Greeter — Streamlit App

---

## Prerequisites

- AWS CLI installed and configured (`aws configure`)
- Docker Desktop running
- An AWS account with permissions for ECR, ECS, IAM, VPC
- Your Anthropic API key

---

## Step 1 — Set Environment Variables

```bash
export AWS_REGION=us-east-1
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export ECR_REPO_NAME=streamlit-greeter
export ECS_CLUSTER=streamlit-cluster
export ECS_SERVICE=streamlit-service
export ECS_TASK=streamlit-task
export IMAGE_TAG=latest
```

---

## Step 2 — Create ECR Repository & Push Image

```bash
# Create ECR repo
aws ecr create-repository \
  --repository-name $ECR_REPO_NAME \
  --region $AWS_REGION

# Authenticate Docker to ECR
aws ecr get-login-password --region $AWS_REGION \
  | docker login --username AWS \
    --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# Build the Docker image
docker build -t $ECR_REPO_NAME .

# Tag image for ECR
docker tag $ECR_REPO_NAME:$IMAGE_TAG \
  $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO_NAME:$IMAGE_TAG

# Push image to ECR
docker push \
  $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO_NAME:$IMAGE_TAG
```

---

## Step 3 — Store API Key in AWS Secrets Manager

```bash
aws secretsmanager create-secret \
  --name anthropic-api-key \
  --secret-string '{"ANTHROPIC_API_KEY":"sk-ant-YOUR_KEY_HERE"}' \
  --region $AWS_REGION
```

---

## Step 4 — Create IAM Role for ECS Task

```bash
# Create trust policy
cat > ecs-trust-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "ecs-tasks.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
EOF

# Create the role
aws iam create-role \
  --role-name ecsTaskExecutionRole-streamlit \
  --assume-role-policy-document file://ecs-trust-policy.json

# Attach managed policies
aws iam attach-role-policy \
  --role-name ecsTaskExecutionRole-streamlit \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy

aws iam attach-role-policy \
  --role-name ecsTaskExecutionRole-streamlit \
  --policy-arn arn:aws:iam::aws:policy/SecretsManagerReadWrite
```

---

## Step 5 — Create ECS Cluster

```bash
aws ecs create-cluster \
  --cluster-name $ECS_CLUSTER \
  --capacity-providers FARGATE \
  --region $AWS_REGION
```

---

## Step 6 — Register ECS Task Definition

Save this as `task-definition.json` (replace placeholders):

```json
{
  "family": "streamlit-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::YOUR_ACCOUNT_ID:role/ecsTaskExecutionRole-streamlit",
  "taskRoleArn": "arn:aws:iam::YOUR_ACCOUNT_ID:role/ecsTaskExecutionRole-streamlit",
  "containerDefinitions": [
    {
      "name": "streamlit-greeter",
      "image": "YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/streamlit-greeter:latest",
      "portMappings": [
        { "containerPort": 8501, "protocol": "tcp" }
      ],
      "essential": true,
      "secrets": [
        {
          "name": "ANTHROPIC_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:YOUR_ACCOUNT_ID:secret:anthropic-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/streamlit-greeter",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8501/_stcore/health || exit 1"],
        "interval": 30,
        "timeout": 10,
        "retries": 3,
        "startPeriod": 30
      }
    }
  ]
}
```

```bash
# Create CloudWatch log group
aws logs create-log-group \
  --log-group-name /ecs/streamlit-greeter \
  --region $AWS_REGION

# Register task definition
aws ecs register-task-definition \
  --cli-input-json file://task-definition.json \
  --region $AWS_REGION
```

---

## Step 7 — Create Security Group

```bash
# Get default VPC
VPC_ID=$(aws ec2 describe-vpcs \
  --filters Name=isDefault,Values=true \
  --query 'Vpcs[0].VpcId' --output text)

# Create security group
SG_ID=$(aws ec2 create-security-group \
  --group-name streamlit-sg \
  --description "Streamlit app security group" \
  --vpc-id $VPC_ID \
  --query 'GroupId' --output text)

# Allow inbound on port 8501
aws ec2 authorize-security-group-ingress \
  --group-id $SG_ID \
  --protocol tcp \
  --port 8501 \
  --cidr 0.0.0.0/0

echo "Security Group ID: $SG_ID"
```

---

## Step 8 — Create & Run ECS Service

```bash
# Get public subnet IDs
SUBNET_IDS=$(aws ec2 describe-subnets \
  --filters Name=vpc-id,Values=$VPC_ID Name=defaultForAz,Values=true \
  --query 'Subnets[*].SubnetId' \
  --output text | tr '\t' ',')

# Create ECS service
aws ecs create-service \
  --cluster $ECS_CLUSTER \
  --service-name $ECS_SERVICE \
  --task-definition $ECS_TASK \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNET_IDS],securityGroups=[$SG_ID],assignPublicIp=ENABLED}" \
  --region $AWS_REGION
```

---

## Step 9 — Get Public IP & Access App

```bash
# Wait for task to start
sleep 30

# Get task ARN
TASK_ARN=$(aws ecs list-tasks \
  --cluster $ECS_CLUSTER \
  --service-name $ECS_SERVICE \
  --query 'taskArns[0]' --output text)

# Get ENI (network interface) ID
ENI_ID=$(aws ecs describe-tasks \
  --cluster $ECS_CLUSTER \
  --tasks $TASK_ARN \
  --query 'tasks[0].attachments[0].details[?name==`networkInterfaceId`].value' \
  --output text)

# Get public IP
PUBLIC_IP=$(aws ec2 describe-network-interfaces \
  --network-interface-ids $ENI_ID \
  --query 'NetworkInterfaces[0].Association.PublicIp' \
  --output text)

echo "✅ App is live at: http://$PUBLIC_IP:8501"
```

---

## Cleanup (Avoid AWS Charges)

```bash
# Scale down service
aws ecs update-service --cluster $ECS_CLUSTER --service $ECS_SERVICE --desired-count 0

# Delete service
aws ecs delete-service --cluster $ECS_CLUSTER --service $ECS_SERVICE --force

# Delete cluster
aws ecs delete-cluster --cluster $ECS_CLUSTER

# Delete ECR repo
aws ecr delete-repository --repository-name $ECR_REPO_NAME --force

# Delete secret
aws secretsmanager delete-secret --secret-id anthropic-api-key --force-delete-without-recovery
```

---

## Local Development (No AWS Needed)

```bash
# Run locally with Docker
docker build -t streamlit-greeter .
docker run -p 8501:8501 -e ANTHROPIC_API_KEY=your_key_here streamlit-greeter

# Open browser at:
# http://localhost:8501
```

---

## Architecture Overview

```
User Browser
     │
     ▼
[AWS ECS Fargate]
     │
     ├── Docker Container (Streamlit App)
     │       └── app.py (Claude API calls)
     │
     ├── AWS ECR (Container Registry)
     ├── AWS Secrets Manager (API Key)
     └── CloudWatch Logs (Monitoring)
```

---

## Estimated AWS Cost (Fargate, us-east-1)

| Resource         | Spec          | Est. Cost/month |
|------------------|---------------|-----------------|
| Fargate (CPU)    | 0.5 vCPU      | ~$10–15         |
| Fargate (Memory) | 1 GB          | ~$3–5           |
| ECR Storage      | < 1 GB        | ~$0.10          |
| Data Transfer    | Varies        | ~$1–3           |
| **Total**        |               | **~$15–25/mo**  |

> 💡 Tip: Stop the service when not in use to save costs!
