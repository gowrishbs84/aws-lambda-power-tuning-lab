# AWS Lambda Performance and Cost Optimization Lab

## Objective

Explore how Lambda memory allocation affects execution duration and compute cost. Use repeatable measurements to select a memory configuration that meets performance goals without unnecessary spending.

**Status:** Starter implementation. AWS deployment, benchmark data, screenshots, API load tests, Terraform and CI/CD automation have not yet been completed. The test workload is synthetic and does not perform real payments.

## Architecture

```mermaid
flowchart LR
    A[Manual execution] --> B[AWS Step Functions Power Tuning]
    B --> C[Dedicated benchmark Lambda]
    C --> D[Duration and cost analysis]
    D --> E[Review recommendation]
```

Later phases will add API Gateway, concurrent API testing, Terraform, GitHub Actions with OIDC, S3 evidence storage, and a gated configuration change.

## 1. Create the benchmark Lambda

1. Use a sandbox account and choose one region (example: us-west-2).
2. Open AWS Lambda and create an ordinary Lambda event function named `power-tuning-demo` using a supported Python 3 runtime and x86_64 architecture.
3. Use a new basic Lambda execution role for CloudWatch logging. No database, network, or payment permissions are needed.
4. Start at 128 MB memory and set timeout to 30 seconds. Paste the code from [src/lambda_function.py](src/lambda_function.py) in the Lambda editor (handler `lambda_function.lambda_handler`) and deploy.
5. Create a test event using [examples/test-event.json](examples/test-event.json). Run it and check statusCode 200 and the checksum. Save the log's Duration, Billed Duration, Memory Size, and Max Memory Used.
6. Change to 1024 MB, wait for the update to finish, and run the same input again. Repeat invocations to reduce the effect of one-off variance.

Optional local check: from the repository root, run `python -m unittest discover -s tests -v`.

## 2. Deploy the open-source tuner

Use the deployment instructions at [AWS Lambda Power Tuning](https://github.com/alexcasalboni/aws-lambda-power-tuning/blob/master/README-DEPLOY.md). For the first lab use the Serverless Application Repository (SAR) deployment in the same region as the test Lambda.

Search for `aws-lambda-power-tuning`, enable viewing applications that create custom IAM roles, review the requested permissions, restrict the tuner to the dedicated benchmark function and its required versions/aliases (consult the upstream IAM guide for the chosen release), then deploy. Inspect the CloudFormation stack and its resources. Do not grant access to unrelated production functions.

## 3. Run the state machine

1. In Step Functions, find the state machine deployed by the tuner.
2. Select Start execution.
3. Paste the JSON from [examples/power-tuning-input.json](examples/power-tuning-input.json), replacing the example Lambda ARN with your function ARN. Keep `autoOptimize` false; the lab only recommends a setting.
4. Wait for the execution to succeed and inspect its output. Open the visualization URL in the output.
5. Capture the chart and record the invocation count, measured duration, cost estimate, region, architecture, runtime and date for reproducibility.
6. Use 10 invocations initially as a smoke benchmark, then repeat with more representative samples (e.g. 50 per configuration) if results are stable and budget permits. Compare cost, speed, and balanced strategies, or rank the same measured data by your chosen latency constraints. Use only test resources: the tuner invokes real functions and temporarily changes configuration/creates versions and aliases.

## 4. Interpret the evidence

Approximate standard on-demand Lambda compute cost = configured memory in GB × billed execution duration in seconds × regional architecture-specific GB-second price. Request charges and downstream services are separate. Use the actual billed duration and rate.

| Memory | Average duration | Estimated compute cost | API p95 | Error rate |
| ---: | ---: | ---: | ---: | ---: |
| 128 MB | Pending | Pending | Pending | Pending |
| 256 MB | Pending | Pending | Pending | Pending |
| 512 MB | Pending | Pending | Pending | Pending |
| 1024 MB | Pending | Pending | Pending | Pending |
| 1536 MB | Pending | Pending | Pending | Pending |
| 2048 MB | Pending | Pending | Pending | Pending |

Record raw measurements in [reports/results-template.csv](reports/results-template.csv). No measured savings are claimed until the lab has been executed.

## 5. Proposed next phases (not implemented)

- API Gateway HTTP API backed by this Lambda, with a controlled test endpoint; use Postman or k6 for concurrent load and Newman for functional smoke tests.
- Repeat tests at identical load, payloads, runtime, and architecture. Report p50/p95/p99, throughput, response errors, cold/warm behavior, and cost per million requests. Choose the least-cost setting that meets an explicit latency and error SLO; test more closely spaced memory sizes around the best candidate.
- Manage infrastructure with Terraform; make approved memory changes through the same source of truth.
- GitHub Actions: use short-lived AWS credentials through OIDC and least-privilege, scoped IAM roles. Add an environment approval gate before applying a change and verify rollback.
- Store sanitized demo outputs in Git; retain detailed private evidence in a restricted, encrypted, versioned S3 bucket with lifecycle policies. Do not publish raw account details, tokens or customer data.

## Screenshot checklist

Save your own screenshots under `screenshots/` and add Markdown image links after capturing them:

- Lambda initial settings and baseline execution metrics
- Step Functions deployment and successful execution graph
- Cost vs. duration visualization
- API load test and final recommendation (future phase)
- Terraform plan, GitHub workflow and approval (future phase)

Redact AWS account IDs, secrets, authorization headers, and any real customer or payment data.

## Cleanup and cost

After the experiment, remove the lab's SAR/CloudFormation stack and test function if no longer needed. Review test-only CloudWatch log groups and any other lab resources. AWS usage is billable; credits and free-tier limits are account-specific. Do not use the lab against production payment systems.

## References and attribution

Independent learning implementation inspired by Mahesh Devendran's [aws-powertuning reference project](https://github.com/mdevendr/aws-powertuning). The power-tuning state machine is the open-source [AWS Lambda Power Tuning project](https://github.com/alexcasalboni/aws-lambda-power-tuning) by Alex Casalboni and contributors. This repository uses original lab code; results from the reference project are not presented as our own.

- [Lambda memory configuration](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- [Lambda pricing](https://aws.amazon.com/lambda/pricing/)
- [GitHub Actions OIDC with AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [Postman performance testing](https://learning.postman.com/docs/tests-and-scripts/test-apis/performance-testing)
