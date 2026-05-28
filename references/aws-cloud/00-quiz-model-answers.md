# Phase 1 Quiz — AWS Cloud Senior-Level Model Answers

## Q1: IAM Setup for ECS Fargate (S3 + RDS)

**Senior answer:**

Two separate roles:

1. **Task execution role** (assumed by ECS agent):
   - `ecr:GetDownloadUrlForLayer`, `ecr:BatchGetImage` (pull container image)
   - `logs:CreateLogStream`, `logs:PutLogEvents` (CloudWatch logs)
   - `secretsmanager:GetSecretValue` (fetch DB credentials)

2. **Task role** (assumed by the application container):
   - `s3:GetObject` on the specific bucket/prefix
   - `rds-db:connect` (if using IAM database authentication) — otherwise, the app uses a user/pass from Secrets Manager
   - `kms:Decrypt` if S3 or RDS uses customer-managed KMS keys

Trust policy for both: `ecs-tasks.amazonaws.com`.

No resource-based policies needed on S3/RDS when using the same account — role-based authorization is sufficient. Cross-account requires both role + resource policy.

## Q2: SQS Backlog — 100K in / 10K out

**Senior answer:**

Primary fix: **scale consumers based on queue depth**.

- Attach a CloudWatch alarm on `ApproximateNumberOfMessagesVisible` to trigger an **ASG scale-out** at a threshold (e.g., > 1000 messages per instance).
- Increase **concurrent processing per instance** by adding worker threads (not just more instances).
- Set `maxReceiveCount = 3` on the **DLQ** redrive policy to catch poison pills after 3 failed attempts.

Message visibility timeout should match your expected processing time + a buffer. It doesn't increase throughput — it prevents other consumers from picking up an in-flight message.

## Q3: Gateway Endpoint vs Interface Endpoint (PrivateLink)

| Aspect | Gateway Endpoint | Interface Endpoint |
|---|---|---|
| How it works | Prefix list in route table | ENI with private IP |
| Cost | Free | $/hour + $/GB data processed |
| Services | S3, DynamoDB only | Most AWS services (S3, Lambda, SQS, etc.) |
| Cross-region | No | Technically yes via VPC peering/TGW |
| Security Groups | No | Yes (attached to ENI) |
| On-premises access | No (via Direct Connect only with route propagation) | Yes (via PrivateLink + Direct Connect/VPN) |

Use Gateway for S3/DynamoDB (free, no complexity). Use Interface for everything else — especially when you need SG filtering or on-premises access.

## Q4: ALB 502 Debugging Checklist

**Senior answer** (in order):

1. **Check ALB access logs** — see the actual `target_status_code`. A 502 usually means the target returned something invalid or timed out.
2. **Check target group health checks** — failing targets are removed from rotation, causing new connections to hit overloaded remaining targets.
3. **Check ALB idle timeout (60s default)** — if your app takes > 60s to respond, the ALB closes the connection and returns 502.
4. **Check target response** — is the app sending a valid HTTP response? Missing `Content-Length` or chunked encoding issues cause 502.
5. **Check security groups** — does the ALB's SG allow traffic to the target's SG on the correct port?
6. **Check `connection_terminated` metrics** — targets closing connections prematurely.

## Q5: gp3 vs io2 EBS for RDS

**Senior answer:**

| | gp3 | io2 |
|---|---|---|
| Max IOPS | 16,000 | 256,000 (io2 Block Express) |
| Durability | 99.8–99.9% | 99.999% |
| Use case | General purpose, most RDS workloads | Mission-critical, sustained high IOPS > 16K |

**gp3** is the default for 95% of RDS instances — 3,000 IOPS included, scales to 16,000 at $0.005/provisioned IOPS over baseline.

**io2** is for when gp3's max is insufficient (DB with 50K+ sustained IOPS) or when the higher durability SLA matters (financial systems, healthcare).

Choose your **RDS instance type** for compute + memory, then choose **EBS volume type** for storage performance. They're independent decisions.
