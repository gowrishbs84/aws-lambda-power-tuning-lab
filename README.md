# AWS Lambda Performance and Cost Optimization Lab

A hands-on serverless performance engineering lab that benchmarks a CPU-intensive Python Lambda function, compares invocation duration and estimated cost across six memory configurations, and validates two configurations through API load testing.

**Benchmark date:** December 7, 2026 | **Region:** `us-east-1`

**Status:** Manual AWS deployment, Lambda benchmarking, Step Functions Power Tuning and Postman load testing completed. Infrastructure as code and CI/CD automation are planned, not implemented.

## Results at a glance

| Metric | Baseline | Improved | Change |
|---|---:|---:|---:|
| Mean Lambda duration (128 → 1024 MB) | 2,633.09 ms | 337.48 ms | 87.2% lower |
| Mean API response (512 → 1024 MB) | 761 ms | 403 ms | 47.0% lower |
| API P95 (512 → 1024 MB) | 828 ms | 453 ms | 45.3% lower |
| API throughput (512 → 1024 MB) | 6.06 req/s | 10.79 req/s | 78.1% higher |
| API error / failure rate | 0% / 0% | 0% / 0% | No observed failures |

**Recommendation:** 1024 MB is the stronger of the two API-tested memory configurations. In the direct Lambda tuning experiment, 128 MB was the lowest-cost option and 2048 MB was the fastest. Further API testing at 1536 MB and 2048 MB would help establish the best overall latency/cost trade-off.

![Measured Lambda invocation cost and duration](screenshots/power-tuning-results.webp)

## Architecture

```mermaid
flowchart LR
    A[Manual benchmark] --> B[Step Functions Power Tuning]
    B --> C[Python benchmark Lambda]
    C --> D[Duration and cost analysis]
    P[Postman load test] --> G[API Gateway]
    G --> C
    C --> L[CloudWatch Logs]
    D --> R[Configuration recommendation]
    P --> R
```

The tuner was deployed through the Serverless Application Repository (SAR), backed by AWS CloudFormation. A temporary API Gateway endpoint was used for the API experiment and was removed afterward.

## 1. Benchmark workload

The dedicated Lambda function, `performance-tuning-demo`, runs a deterministic SHA-256 workload. It has no external dependencies or business side effects; it is not a payment-processing service.

- Default workload: 250,000 SHA-256 hashing rounds.
- Accepted range: 1–1,000,000 integer rounds.
- Accepts direct Lambda test events and API Gateway proxy events.
- Returns a JSON response containing the rounds and checksum, or an HTTP 400 error for invalid inputs.

Source: [src/lambda_function.py](src/lambda_function.py).

![Python benchmark implementation](screenshots/lambda-function.png)

### Local verification

From the repository root:

```shell
python -m unittest discover -s tests -v
```

### Test event

```json
{
  "rounds": 250000
}
```

See [examples/test-event.json](examples/test-event.json).

## 2. Manual Lambda execution

The same workload was tested at 128 MB and 1024 MB of configured memory. All three captured invocations returned status 200 and the same checksum.

| Memory | Handler duration | Billed duration | Init duration | Max memory used |
|---:|---:|---:|---:|---:|
| 128 MB | 2,749.24 ms | 2,864 ms | 114.69 ms | 40 MB |
| 1024 MB | 333.27 ms | 473 ms | 139.09 ms | 40 MB |
| 1024 MB (repeat) | 335.46 ms | 336 ms | Not reported | 40 MB |

These are individual execution observations, not the averages from the tuner. The unchanged peak memory usage and large duration reduction are consistent with a CPU-bound workload benefiting from increased CPU allocation. The repeat invocation did not report an initialization duration.

### 128 MB baseline

![128 MB Lambda execution](screenshots/lambda-128mb.webp)

### 1024 MB execution

![1024 MB Lambda execution with initialization](screenshots/lambda-1024mb-cold.webp)

[1024 MB repeat invocation](screenshots/lambda-1024mb-repeat.webp)

## 3. Deploy AWS Lambda Power Tuning

The open-source AWS Lambda Power Tuning application was deployed in the same region as the benchmark function. The application overview showed 20 resources, including helper Lambda functions, log groups, a Step Functions state machine and an IAM role.

![Power Tuning application resources](screenshots/power-tuning-deployment.webp)

[State machine and additional deployed resources](screenshots/power-tuning-state-machine.webp)

For reproduction, follow the upstream [deployment instructions](https://github.com/alexcasalboni/aws-lambda-power-tuning/blob/master/README-DEPLOY.md). Review requested permissions and restrict access to the isolated test function and required versions/aliases. Never target a production function in this lab.

## 4. Step Functions benchmark

The tuning execution used the following input (account ID replaced with a placeholder):

```json
{
  "lambdaARN": "arn:aws:lambda:us-east-1:YOUR_ACCOUNT_ID:function:performance-tuning-demo",
  "powerValues": [128, 256, 512, 1024, 1536, 2048],
  "num": 10,
  "payload": {
    "rounds": 250000
  },
  "strategy": "cost",
  "autoOptimize": false,
  "parallelInvocation": false,
  "includeOutputResults": true
}
```

The repository's [example tuning input](examples/power-tuning-input.json) is a reusable template; substitute the actual function ARN, region and name before executing. Ten invocations per configuration were requested. Automatic optimization was disabled so the recorded recommendation would not automatically become the deployed memory setting.

[Execution input screenshot](screenshots/step-functions-input.webp)

The captured execution graph shows the successful path through initialization, publishing, branching/execution, cleanup, analysis and optimization.

![Successful Step Functions execution graph](screenshots/step-functions-execution.webp)

## 5. Power Tuning results

These values are transcribed from the actual state machine output. The estimates are historical results of this specific run, not current AWS price quotes.

| Memory | Average duration (ms) | Estimated cost/invocation (USD) | Estimated cost per million (USD) |
|---:|---:|---:|---:|
| 128 MB | 2,633.09 | 0.0000055314 | 5.53 |
| 256 MB | 1,396.62 | 0.0000058674 | 5.87 |
| 512 MB | 714.39 | 0.0000060060 | 6.01 |
| **1024 MB** | **337.48** | **0.0000056784** | **5.68** |
| 1536 MB | 223.52 | 0.0000056448 | 5.64 |
| 2048 MB | 181.73 | 0.0000061488 | 6.15 |

- **Best cost:** 128 MB, as recommended by the configured cost strategy.
- **Best time:** 2048 MB.
- **1024 MB vs. 128 MB:** approximately 87.2% lower mean duration for about $0.15 more in estimated cost per million invocations.
- **1024 MB vs. 512 MB:** approximately 52.8% lower mean Lambda duration and 5.5% lower estimated per-invocation cost.
- **1536 MB:** promising alternative with lower estimated cost and duration than 1024 MB in the direct benchmark, but not yet validated by the API experiment.

The state machine reported an execution cost of $0.0006 and Lambda tuning cost of approximately $0.00036393. These are separate from the per-invocation estimates above. The per-million estimates are simple extrapolations of the tuner's average price; they are not complete API system costs or actual bills. API Gateway, logs, other services, request charges where applicable, discounts and free-tier effects must be evaluated separately.

[State machine output — recommendation](screenshots/step-functions-output-1.webp) · [State machine output — complete memory statistics](screenshots/step-functions-output-2.png)

## 6. API Gateway and Postman performance testing

A temporary API Gateway endpoint backed by the benchmark Lambda was tested using Postman. Both comparison runs used the `GET test1` request, five virtual users, a fixed load profile and a two-minute test window.

| Metric | 512 MB (run #3) | 1024 MB (run #2) |
|---|---:|---:|
| Virtual users | 5 | 5 |
| Duration | 2 min | 2 min |
| Total requests | 734 | 1,299 |
| Requests/sec (summary) | 6.06 | 10.79 |
| Average response time | 761 ms | 403 ms |
| P90 | 809 ms | 445 ms |
| P95 | 828 ms | 453 ms |
| P99 | 865 ms | 472 ms |
| Error rate | 0.00% | 0.00% |
| Failure rate | 0.00% | 0.00% |

The Postman summary throughput figures are used consistently above. The detailed request row in run #2 reports 10.75 req/s. Memory configurations are based on the test setup; the report screenshots do not themselves display Lambda memory allocation.

### 512 MB load test

![Postman performance test at 512 MB](screenshots/postman-512mb.webp)

### 1024 MB load test

![Postman performance test at 1024 MB](screenshots/postman-1024mb.webp)

### Comparison

![Postman comparison of 512 MB and 1024 MB](screenshots/postman-comparison.webp)

At the tested load, 1024 MB produced 565 additional requests and lower average and tail latency, with no observed errors in either run. End-to-end API response latency is distinct from Lambda handler duration and includes additional overhead.

A higher-load attempt at 20 virtual users was stopped because of local load-generator resource limitations. It is excluded from the comparable results. Postman's CPU and memory readings describe the load generator, not the Lambda runtime. Effective API request payloads and cold/warm proportions were not independently recorded in these reports. This small, synthetic experiment is not evidence of maximum production throughput or an SLA.

## 7. Engineering recommendation

Select **1024 MB as the preferred candidate among the two API-tested configurations**, subject to a repeatable latency and cost target. It delivered substantially better response times and throughput than 512 MB, while direct tuning also showed a slightly lower estimated invocation cost.

Before adopting any production setting:

1. Repeat controlled tests at the same workload and more representative sample sizes.
2. Validate 1536 MB and 2048 MB under the same API load.
3. Define an explicit p95 latency target, acceptable error rate and cost budget.
4. Compare total service costs, cold starts and performance under sustained traffic.
5. Make approved configuration changes with a rollback plan.

No production deployment or permanent memory configuration change is claimed.

## Repository structure

```text
aws-lambda-power-tuning-lab/
├── examples/
│   ├── power-tuning-input.json
│   └── test-event.json
├── reports/
│   └── results-template.csv
├── screenshots/
├── src/
│   └── lambda_function.py
├── tests/
│   └── test_lambda.py
└── README.md
```

Use [reports/results-template.csv](reports/results-template.csv) for future repeatable measurements. All image references in this README are relative to the repository root.

## 8. Next phase — CI/CD and infrastructure automation (planned)

The manual experiment is complete. The next phase will automate the same evidence collection and review process:

- GitHub Actions with a manually triggered workflow and short-lived AWS OIDC credentials.
- Least-privilege IAM permissions scoped to the repository, trusted branch/environment and dedicated tuning resources.
- Start the Step Functions execution, wait for completion, and collect the JSON results as workflow artifacts.
- Compare results against performance and cost thresholds, without automatically applying a memory change.
- Manage the benchmark infrastructure with Terraform, review the plan and use an approval gate for any configuration change.
- Optionally retain detailed evidence in a restricted, encrypted S3 bucket with lifecycle policies.

These are planned capabilities; no CI/CD execution, Terraform deployment or automated approval is represented as completed.

## Cleanup and security

The temporary API Gateway test endpoint was removed after load testing. Review and remove other lab resources (the tuner stack, dedicated benchmark function and log groups) when no longer needed. AWS experiments can incur charges.

The screenshots are original private-lab evidence and some contain AWS account identifiers, ARNs and resource names. Keep them private; mask identifiers and review all images and Git history for credentials or sensitive information before any public release. Never commit credentials, real customer data or payment information.

## References and attribution

Independent learning implementation inspired by Mahesh Devendran's [aws-powertuning reference project](https://github.com/mdevendr/aws-powertuning). The tuning state machine is the open-source [AWS Lambda Power Tuning project](https://github.com/alexcasalboni/aws-lambda-power-tuning) by Alex Casalboni and contributors. Benchmark screenshots and numerical results in this README are from this lab, not the reference project.

- [AWS Lambda memory configuration](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- [AWS Lambda pricing](https://aws.amazon.com/lambda/pricing/)
- [GitHub Actions OIDC with AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [Postman performance testing](https://learning.postman.com/docs/tests-and-scripts/test-apis/performance-testing)
