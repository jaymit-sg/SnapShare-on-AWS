# SnapShare Frontend — Instagram-style photo feed

This is a no-build, beginner-friendly HTML/CSS/JavaScript frontend. It uses the existing `snapshare-api` Lambda function through an API Gateway HTTP API.

## 1. Create the API Gateway HTTP API

1. Open **API Gateway → Create API → HTTP API → Build**.
2. Add an integration: choose the existing `snapshare-api` Lambda function.
3. Add a route: **POST /api** and attach it to the Lambda integration.
4. Choose your AWS Region and create/deploy the API.
5. Copy the API's **Invoke URL**. It usually looks like `https://abc123.execute-api.ap-south-1.amazonaws.com`.
6. In `frontend/index.html`, replace `PASTE_API_GATEWAY_INVOKE_URL_HERE` with the Invoke URL. Do not add `/api` to the value; the page adds that route itself.

The Lambda code already reads the JSON request body and supports `create_upload_url`, `save_post`, `list_posts`, and `get_download_url` actions.

## 2. Configure API Gateway CORS

In the HTTP API CORS settings, allow:

- Allowed origins: `http://localhost:8000` for local testing. If hosting the page elsewhere, add that exact origin too.
- Allowed methods: `POST`, `OPTIONS`
- Allowed headers: `content-type`, `authorization`

Save the CORS configuration and redeploy if your API stage requires it. For a short classroom demo you can use `*` as the allowed origin, but a specific origin is better.

## 3. Configure S3 bucket CORS

The browser uploads the actual image directly to S3 using a pre-signed PUT URL. In the S3 bucket, open **Permissions → Cross-origin resource sharing (CORS)** and add a rule. For local testing, `http://localhost:8000` is the allowed origin. Add your deployed frontend origin if applicable.

```json
[
  {
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["PUT", "GET", "HEAD"],
    "AllowedOrigins": ["http://localhost:8000"],
    "ExposeHeaders": ["ETag"],
    "MaxAgeSeconds": 3000
  }
]
```

If you serve the frontend from a different origin, replace or add that exact origin. Keep the bucket private and keep Block Public Access enabled.

## 4. Run the frontend locally

Open a terminal in the `frontend` folder and run:

```bash
python -m http.server 8000
```

Then open `http://localhost:8000` in a browser. Do not open the file directly with a `file://` URL; use the local web server so browser CORS behavior is consistent.

Choose a small JPEG, PNG or WEBP file, add a caption and click **Publish photo**. The page will:

1. Call Lambda to request a pre-signed S3 upload URL.
2. Upload the image bytes directly to S3.
3. Call Lambda to save post metadata in DynamoDB.
4. Refresh the feed and request pre-signed download URLs for the photos.

## 5. Common issues

- **CORS error on `/api`:** Check HTTP API CORS allowed origin, method and `content-type` header.
- **CORS error on S3 PUT:** Check the bucket CORS rule includes the page's exact origin and `PUT`.
- **403 from S3:** Ensure the Lambda execution role has `s3:PutObject` and `s3:GetObject` on `arn:aws:s3:::YOUR_BUCKET_NAME/photos/*`, and that the PUT request uses the same `Content-Type` as the pre-signed URL request.
- **Lambda 500 / DynamoDB error:** Check Lambda environment variables and execution-role permissions.
- **API 404:** Confirm the route is `POST /api` and that the frontend `API_BASE_URL` is the correct Invoke URL.

## Teaching note

The UI resembles a small social photo feed, but it is deliberately not a production social network: there is no authentication, user authorization, moderation, likes workflow, pagination, or abuse protection. Use only non-sensitive demo photos. Remove workshop resources after the class if they are no longer needed.
