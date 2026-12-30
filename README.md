**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Full HTML Showcase on AWS

[![S3 and CloudFront lab validation](https://github.com/guimotta11/Full-HTML-Showcase/actions/workflows/showcase-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/Full-HTML-Showcase/actions/workflows/showcase-lab.yml)

I adapted two HTML exercises, a movie ranking and a birthday invitation, into a static site with a private S3 origin. CloudFront serves the site over HTTPS. A CloudFront Function maps short URLs to the original HTML files. I used S3 Versioning to test a content update and restore the previous home page.

[Deployment and rollback guide](aws-lab/README.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## AWS test results

On December 30, 2026 (UTC), I deployed the stack in `us-east-2` and published eight files. An anonymous request to S3 returned **HTTP 403**. CloudFront redirected HTTP to HTTPS with **301** and served the five pages and two PNG previews with **HTTP 200**. I verified the four short routes with and without a trailing slash, the five security headers and the custom HTTP 404 page. All three repeat requests to `/movies` were cache hits.

I published a temporary change to the home page and verified it after invalidating `/` and `/index.html`. I then copied the previous S3 version back, invalidated both paths again and confirmed that both URLs returned the original bytes. The browser test verified all four navigation links, the return to the home page and both preview images.

[Evidence](aws-lab/evidence/showcase.json)
