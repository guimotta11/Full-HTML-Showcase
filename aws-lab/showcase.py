"""Publish and validate the versioned HTML showcase on a dedicated CloudFormation stack."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
from urllib.error import HTTPError
from urllib.request import urlopen
from uuid import uuid4

import boto3

SITE = Path(__file__).resolve().parent.parent / "4.3 HTML Porfolio Project"
ROUTES = {
    "/": "index.html",
    "/movies": "public/movieranking.html",
    "/birthday": "public/birthdayinvite.html",
    "/about": "public/about.html",
    "/contact": "public/contact.html",
}
FILES = (*ROUTES.values(), "404.html", "assets/images/birthday.png", "assets/images/movies.png")
HOME_PATHS = ["/", "/index.html"]


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def session_for(region, profile):
    command = [os.environ.get("AWS_CLI", "aws"), "configure", "export-credentials", "--format", "process"]
    if profile:
        command.extend(["--profile", profile])
    credentials = json.loads(subprocess.check_output(command, text=True))
    return boto3.Session(
        aws_access_key_id=credentials["AccessKeyId"],
        aws_secret_access_key=credentials["SecretAccessKey"],
        aws_session_token=credentials.get("SessionToken"),
        region_name=region,
    )


def site_files():
    files = {}
    for name in FILES:
        data = (SITE / name).read_bytes()
        files[name] = data.replace(b"\r\n", b"\n") if name.endswith(".html") else data
    return files


def upload(s3, bucket, key, body):
    html = key.endswith(".html")
    result = s3.put_object(
        Bucket=bucket, Key=key, Body=body,
        ContentType="text/html; charset=utf-8" if html else "image/png",
        CacheControl="public, max-age=0, s-maxage=600" if html else "public, max-age=3600",
    )
    return result.get("VersionId")


def invalidate(cloudfront, distribution, paths):
    result = cloudfront.create_invalidation(
        DistributionId=distribution,
        InvalidationBatch={"CallerReference": str(uuid4()), "Paths": {"Quantity": len(paths), "Items": paths}},
    )
    cloudfront.get_waiter("invalidation_completed").wait(
        DistributionId=distribution, Id=result["Invalidation"]["Id"],
        WaiterConfig={"Delay": 5, "MaxAttempts": 100},
    )


def get(url):
    try:
        with urlopen(url, timeout=20) as response:
            return response.status, response.headers, response.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()


def check_content(url, data, code=200):
    status, headers, body = get(url)
    require(status == code and body == data, "Unexpected HTTP status or content at " + url)
    return headers


def test_release(s3, cloudfront, bucket, distribution, url, original):
    current = s3.get_object(Bucket=bucket, Key="index.html")
    version = current.get("VersionId")
    require(version and version != "null" and current["Body"].read() == original,
            "Publish the original home page to a versioned bucket first")
    updated = original.replace(b"</main>", b"  <p>Release 2</p>\n  </main>")
    require(updated != original, "Missing main element")
    try:
        changed = upload(s3, bucket, "index.html", updated)
        require(changed and changed != version, "Expected a new S3 version")
        invalidate(cloudfront, distribution, HOME_PATHS)
        check_content(url + "/", updated)
        print("PASS Updated home page served after invalidation", flush=True)
    finally:
        restored = s3.copy_object(
            Bucket=bucket, Key="index.html", CopySource={"Bucket": bucket, "Key": "index.html", "VersionId": version},
            MetadataDirective="COPY",
        )
        require(restored.get("VersionId") not in (None, version, "null"), "S3 did not create a restored version")
        invalidate(cloudfront, distribution, HOME_PATHS)
        check_content(url + "/", original)
        check_content(url + "/index.html", original)
        print("PASS Original home page restored from S3 and verified at both URLs", flush=True)


def test(session, outputs, region):
    start = datetime.now(timezone.utc)
    bucket, distribution, url = (outputs[k] for k in ("Bucket", "DistributionId", "SiteUrl"))
    s3, cloudfront = session.client("s3"), session.client("cloudfront")
    files = site_files()
    require(all(s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"].values()),
            "S3 public access block is incomplete")
    require(s3.get_bucket_versioning(Bucket=bucket)["Status"] == "Enabled", "S3 versioning is disabled")
    direct = get(f"https://{bucket}.s3.{region}.amazonaws.com/index.html")[0]
    require(direct == 403, "Expected direct anonymous S3 access to return 403")
    print("PASS Private origin and versioning", flush=True)
    routes = {}
    for path, key in ROUTES.items():
        headers = check_content(url + path, files[key])
        require(headers.get_content_type() == "text/html", "Unexpected content type")
        routes[path] = 200
    for path, key in list(ROUTES.items())[1:]:
        check_content(url + path + "/", files[key])
    for key in FILES[-2:]:
        headers = check_content(url + "/" + key, files[key])
        require(headers.get_content_type() == "image/png", "Unexpected image type")
    check_content(url + "/missing-page", files["404.html"], 404)
    print("PASS Five pages, four trailing-slash aliases, two PNGs and a custom 404", flush=True)
    headers = check_content(url + "/", files["index.html"])
    names = ["Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options",
             "Referrer-Policy", "Strict-Transport-Security"]
    require(all(headers.get(name) for name in names), "Missing security response header")
    require(headers["X-Frame-Options"] == "DENY" and headers["X-Content-Type-Options"] == "nosniff",
            "Unexpected security response header")
    cache = [check_content(url + "/movies", files[ROUTES["/movies"]]).get("X-Cache") for _ in range(3)]
    require("Hit from cloudfront" in cache, "No CloudFront cache hit observed")
    print("PASS Security headers and cache hit", flush=True)
    test_release(s3, cloudfront, bucket, distribution, url, files["index.html"])
    return {
        "started_utc": start.isoformat(), "region": region, "files": len(files),
        "anonymous_s3_http": direct, "s3_versioning": "Enabled", "https_routes": routes,
        "trailing_slash_aliases": 4, "png_files_verified": 2, "missing_page_http": 404,
        "security_headers": names, "movie_page_cache_samples": cache,
        "release": {"updated_home_http": 200, "restored_home_http": 200, "restored_bytes_match": True,
                    "invalidations_completed": 2, "paths": HOME_PATHS},
    }


def empty_bucket(s3, bucket):
    # Deleting current objects alone leaves previous versions and delete markers behind.
    while True:
        page = s3.list_object_versions(Bucket=bucket, MaxKeys=1000)
        items = page.get("Versions", []) + page.get("DeleteMarkers", [])
        if not items:
            return
        require(all(item["Key"] in FILES for item in items), "Unexpected object in the lab bucket")
        objects = [{"Key": item["Key"], "VersionId": item["VersionId"]} for item in items]
        result = s3.delete_objects(Bucket=bucket, Delete={"Objects": objects})
        require(not result.get("Errors"), "Failed to remove one or more versions")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["publish", "test", "empty"])
    parser.add_argument("--stack-name", required=True)
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--profile")
    parser.add_argument("--output", type=Path, default=Path("test-evidence.json"))
    args = parser.parse_args()
    session = session_for(args.region, args.profile)
    stack = session.client("cloudformation").describe_stacks(StackName=args.stack_name)["Stacks"][0]
    require(stack["StackStatus"] in ("CREATE_COMPLETE", "UPDATE_COMPLETE"), "Stack is not ready")
    outputs = {item["OutputKey"]: item["OutputValue"] for item in stack["Outputs"]}
    s3 = session.client("s3")
    if args.action == "publish":
        for key, body in site_files().items():
            upload(s3, outputs["Bucket"], key, body)
        invalidate(session.client("cloudfront"), outputs["DistributionId"], ["/*"])
        print("Published", len(FILES), "files at", outputs["SiteUrl"])
    elif args.action == "test":
        result = test(session, outputs, args.region)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
    else:
        empty_bucket(s3, outputs["Bucket"])
        print("Removed all lab object versions and delete markers.")


if __name__ == "__main__":
    main()
