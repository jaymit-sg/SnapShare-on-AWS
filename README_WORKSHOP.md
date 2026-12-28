# SnapShare — AWS Console Workshop Starter

A beginner-friendly teaching starter for a simplified Instagram-style photo sharing app.

## What is included

- `lambda_function.py` — one Python Lambda handler with four actions:
  - `create_upload_url`: creates a 5-minute pre-signed S3 upload URL.
  - `save_post`: checks that the uploaded object exists, then stores post metadata in DynamoDB.
  - `list_posts`: returns up to 50 posts (teaching/demo scale).
  - `get_download_url`: creates a 5-minute pre-signed download URL.
- `test-events/` — JSON test events for the Lambda console.

This is a teaching demo, not a production social network. It has no login, moderation, pagination strategy, user authorization, or robust abuse controls.

## AWS resources to create in the console

Choose one AWS Region and use it consistently.

### 1. S3 bucket

Create a bucket with a globally unique name, e.g. `snapshare-photos-yourinitials-1234`.

- Keep **Block all public access ON**.
- Keep default encryption enabled.
- Do not enable static website hosting.
- Create the bucket.
- You do not need to create a `photos/` folder; S3 prefixes appear when objects are uploaded.

### 2. DynamoDB table

Create a table:

- Table name: `Posts`
- Partition key: `PostId`
- Type: String
- Capacity: On-demand / pay-per-request (if offered in the console).

Wait for the table to become Active.

### 3. Lambda function

Create a function from scratch:

- Function name: `snapshare-api`
- Runtime: a currently supported Python 3.x runtime
- Architecture: x86_64
- Execution role: create a new role with basic Lambda permissions.

Upload `lambda_function.py` as the function code (or paste it into the inline editor). The handler must be `lambda_function.lambda_handler`.

Add environment variables:

- `BUCKET_NAME` = your exact S3 bucket name
- `TABLE_NAME` = `Posts`

### 4. Add permissions to the Lambda execution role

Open Lambda → Configuration → Permissions → click the execution role → Add permissions → Create inline policy.

Use this policy, replacing `YOUR_BUCKET_NAME` with the actual bucket name. The table ARN must be from your account and region; easiest is to select the `Posts` table ARN in the policy editor or replace the placeholder.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "SnapSharePhotoObjects",
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject"],
      "Resource": "arn:aws:s3:::snapshare-photos-yourinitials-1234/photos/*"
    },
    {
      "Sid": "SnapSharePostsTable",
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:Scan", "dynamodb:GetItem"],
      "Resource": "arn:aws:dynamodb:ap-south-1:141559626260:table/Posts"
    }
  ]
}
```

S3 `HeadObject` is authorized by `s3:GetObject`; there is no separate `s3:HeadObject` IAM action. The included policy uses the correct permission.

## Live demo sequence

### A. Test create_upload_url

In Lambda → Test, create a test event named `CreateUploadUrl` and paste:

```json
{
  "action": "create_upload_url",
  "fileName": "first-day.jpg",
  "contentType": "image/jpeg"
}
```

Run the test. Copy the returned `postId`, `photoKey`, and `uploadUrl`.

### B. Upload a real image to S3

The Lambda event only creates a pre-signed URL; it does not contain the image bytes.

For the live upload, use a terminal with `curl` (or Postman). Save the pre-signed URL from the Lambda result as `UPLOAD_URL`, then run:

```bash
curl -X PUT -H "Content-Type: image/jpeg" --upload-file first-day.jpg "PASTE_UPLOAD_URL_HERE"
```

Use a small JPEG file named `first-day.jpg`. A successful S3 PUT normally returns HTTP 200 with an empty response body. The object will be under the returned `photos/...` key.

For Windows PowerShell, `curl` may be an alias. Use `curl.exe`:

```powershell
curl.exe -X PUT -H "Content-Type: image/jpeg" --upload-file .\first-day.jpg "PASTE_UPLOAD_URL_HERE"
```

### C. Save post metadata in DynamoDB

Create a Lambda test event named `SavePost`. Replace the two placeholders with values returned from step A:

```json
{
  "action": "save_post",
  "postId": "PASTE_POST_ID",
  "photoKey": "PASTE_PHOTO_KEY",
  "userName": "Student01",
  "caption": "My first SnapShare post!"
}
```

Run the test. The function checks that the S3 object exists and writes the metadata to the `Posts` table.

### D. Retrieve the feed

Test event:

```json
{
  "action": "list_posts"
}
```

The response should contain the saved post and its `PhotoKey`.

### E. Generate a download link

Test event:

```json
{
  "action": "get_download_url",
  "photoKey": "PASTE_PHOTO_KEY"
}
```

Open the returned `downloadUrl` in a browser to download/view the image. The URL expires after five minutes.

## 90-minute workshop outline

| Time | Activity |
|---|---|
| 0–8 min | Introduce SnapShare and the upload/feed story |
| 8–18 min | Explain S3, Lambda, DynamoDB and the architecture |
| 18–32 min | Create S3 bucket; upload/download a sample file |
| 32–48 min | Create Lambda; paste code; configure environment variables and IAM |
| 48–58 min | Run `create_upload_url` test and upload a real image |
| 58–70 min | Create DynamoDB table; save a post |
| 70–80 min | Retrieve feed and generate a download URL |
| 80–90 min | Recap, student challenge and questions |

If time is tight, create the S3 bucket and DynamoDB table before class, but let students inspect and test them.

## Optional API Gateway extension

After the core console exercise, create an HTTP API and integrate it with the Lambda function. For a simple classroom extension, send JSON bodies containing the `action` and fields shown in the test events. Configure CORS only for the known frontend origin in a real deployment; the demo response currently uses `*` for ease of testing.

Example request body:

```json
{
  "action": "list_posts"
}
```

## Important safety and cost notes

- Keep the S3 bucket private. Never turn off Block Public Access for this workshop.
- Pre-signed URLs are bearer links: anyone who has one can use it until it expires. Do not share them publicly.
- The demo uses `Scan` for a small classroom feed. Do not use this as a scalable production feed design.
- The demo has no authentication or authorization. Do not upload private, sensitive or personal photos.
- AWS usage may incur charges. Use small test files, check the Free Tier / pricing for your account, and delete the demo resources after the workshop if no longer needed.
- Do not use root credentials for student work. Use an instructor-provided sandbox or appropriately permissioned student accounts.

## Optional visual demo: Instagram-style SnapShare frontend

The `frontend/` folder contains a ready-to-run HTML/CSS/JavaScript photo-sharing interface. It lets students choose an image, add a caption, publish it, and see posts in a feed. The browser uploads photo bytes directly to private S3 with a pre-signed URL; Lambda stores and retrieves post metadata in DynamoDB.

Follow `README_FRONTEND.md` to create an API Gateway HTTP API (`POST /api`), configure API Gateway and S3 CORS, set the Invoke URL in `frontend/index.html`, and run the page locally with `python -m http.server 8000`.
