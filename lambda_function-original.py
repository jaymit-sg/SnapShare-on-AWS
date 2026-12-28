import json
import os
import uuid
import base64
import mimetypes
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

BUCKET_NAME = os.environ["BUCKET_NAME"]
TABLE_NAME = os.environ["TABLE_NAME"]
table = dynamodb.Table(TABLE_NAME)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB demo limit


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "OPTIONS,GET,POST"
        },
        "body": json.dumps(body, default=str)
    }


def parse_body(event):
    body = event.get("body")
    if isinstance(body, dict):
        return body
    if not body:
        return event
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    return json.loads(body)


def lambda_handler(event, context):
    """
    SnapShare teaching API.

    Supported actions:
      create_upload_url: return a short-lived S3 PUT URL
      save_post: save photo metadata in DynamoDB
      list_posts: scan and return recent demo posts
      get_download_url: return a short-lived S3 GET URL

    For the console test, use the supplied JSON events. For an API Gateway
    integration, send the action in the JSON request body.
    """
    try:
        action = event.get("action")
        if not action:
            action = parse_body(event).get("action")

        data = parse_body(event)

        if action == "create_upload_url":
            file_name = data.get("fileName", "student-photo.jpg")
            content_type = data.get("contentType", "image/jpeg")
            if content_type not in ALLOWED_TYPES:
                return response(400, {"message": "Use JPEG, PNG or WEBP images."})

            post_id = str(uuid.uuid4())
            safe_name = os.path.basename(file_name).replace(" ", "_")
            key = f"photos/{post_id}/{safe_name}"

            upload_url = s3.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": BUCKET_NAME,
                    "Key": key,
                    "ContentType": content_type
                },
                ExpiresIn=300
            )
            return response(200, {
                "postId": post_id,
                "photoKey": key,
                "uploadUrl": upload_url,
                "expiresInSeconds": 300,
                "nextStep": "PUT the image bytes to uploadUrl with the same Content-Type, then call save_post."
            })

        if action == "save_post":
            post_id = data["postId"]
            photo_key = data["photoKey"]
            caption = str(data.get("caption", ""))[:300]
            user_name = str(data.get("userName", "Student"))[:60]

            # Confirm that the object exists before saving its metadata.
            s3.head_object(Bucket=BUCKET_NAME, Key=photo_key)

            item = {
                "PostId": post_id,
                "UserName": user_name,
                "Caption": caption,
                "PhotoKey": photo_key,
                "CreatedAt": datetime.now(timezone.utc).isoformat(),
                "Likes": 0
            }
            table.put_item(Item=item)
            return response(201, {"message": "Post saved.", "post": item})

        if action == "list_posts":
            result = table.scan(Limit=50)
            posts = result.get("Items", [])
            posts.sort(key=lambda item: item.get("CreatedAt", ""), reverse=True)
            return response(200, {"items": posts})

        if action == "get_download_url":
            photo_key = data["photoKey"]
            download_url = s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": BUCKET_NAME, "Key": photo_key},
                ExpiresIn=300
            )
            return response(200, {"downloadUrl": download_url, "expiresInSeconds": 300})

        return response(400, {
            "message": "Unknown action.",
            "supportedActions": [
                "create_upload_url", "save_post", "list_posts", "get_download_url"
            ]
        })

    except KeyError as exc:
        return response(400, {"message": f"Missing required field: {str(exc)}"})
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "AWS_ERROR")
        message = exc.response.get("Error", {}).get("Message", "AWS request failed")
        return response(500, {"error": code, "message": message})
    except Exception as exc:
        return response(500, {"error": "INTERNAL_ERROR", "message": str(exc)})
