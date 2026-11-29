#!/bin/sh
# LocalStack runs this when S3 is ready. LocalStack 3.0 community keeps no data across restarts,
# so the buckets are created again on every start.
set -e
for bucket in reqagent-staging reqagent-packages reqagent-quarantine reqagent-security reqagent-cases reqagent-repository reqagent-archive reqagent-knowledge; do
  awslocal s3 mb "s3://$bucket" >/dev/null
done
echo "reqagent buckets ready"
