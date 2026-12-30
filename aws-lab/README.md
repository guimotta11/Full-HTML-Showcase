**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Deployment and rollback guide

[Repository README](../README.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

Run the commands from the repository root with Python 3.10+, boto3 and AWS CLI v2. Select a dedicated lab account and check the caller identity. Use the same profile and region in every command. The lab requires permissions for CloudFormation, S3, CloudFront and the corresponding read, publish, invalidation and cleanup operations.

```sh
python -m pip install boto3
aws sts get-caller-identity
```

The S3 bucket blocks public access, uses server-side encryption and keeps object versions. CloudFront signs requests with Origin Access Control (OAC). The bucket policy grants read access to this distribution. A viewer-request function rewrites four paths, with or without a trailing slash. CloudFront redirects HTTP to HTTPS and applies security headers. Missing files return a custom HTTP 404 page, including when the private origin responds with 403.

## Deploy and publish

```sh
aws cloudformation validate-template --template-body file://aws-lab/template.yaml --region us-east-2
aws cloudformation deploy --template-file aws-lab/template.yaml --stack-name full-html-showcase --region us-east-2
```

The publisher uploads the five pages, the error page and two PNG previews. It invalidates the distribution cache after publishing. Wait for CloudFront to finish deploying. When enabling versioning for the first time, allow up to 15 minutes for S3 to propagate the change before writing objects.

```sh
python aws-lab/showcase.py publish --stack-name full-html-showcase --region us-east-2
```

## Test the site and restore the home page

Run the test on a dedicated deployment. The script checks the private origin, response headers, cache hits, page contents and images. It publishes a temporary change to `index.html`, invalidates `/` and `/index.html`, and checks the new content. It then copies the original S3 version back as the current version, invalidates both paths again and compares the restored page byte for byte. The JSON report omits account and resource identifiers.

```sh
python aws-lab/showcase.py test --stack-name full-html-showcase --region us-east-2
```

## AWS test results

On December 30, 2026 (UTC), I deployed the stack in `us-east-2` and published eight files. An anonymous request to S3 returned **HTTP 403**. CloudFront redirected HTTP to HTTPS with **301** and served the five pages and two PNG previews with **HTTP 200**. I verified the four short routes with and without a trailing slash, the five security headers and the custom HTTP 404 page. All three repeat requests to `/movies` were cache hits.

I published a temporary change to the home page and verified it after invalidating `/` and `/index.html`. I then copied the previous S3 version back, invalidated both paths again and confirmed that both URLs returned the original bytes. The browser test verified all four navigation links, the return to the home page and both preview images.

[Evidence](evidence/showcase.json) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## Remove resources

The cleanup command permanently removes all versions and delete markers from the lab bucket. Use only the dedicated test stack. Wait for the distribution to be deleted before checking the final CloudFormation status.

```sh
python aws-lab/showcase.py empty --stack-name full-html-showcase --region us-east-2
aws cloudformation delete-stack --stack-name full-html-showcase --region us-east-2
aws cloudformation wait stack-delete-complete --stack-name full-html-showcase --region us-east-2
```
