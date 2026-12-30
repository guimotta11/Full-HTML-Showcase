**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Full HTML Showcase on AWS

I adapted two HTML exercises, a movie ranking and a birthday invitation, into a static site with a private S3 origin. CloudFront serves the site over HTTPS. A CloudFront Function maps short URLs to the original HTML files. I used S3 Versioning to test a content update and restore the previous home page.

[Deployment and rollback guide](aws-lab/README.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## AWS test results

The CloudFormation template passed validation. The live deployment and rollback test are in progress.
