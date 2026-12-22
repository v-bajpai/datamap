"""Synthetic note archive. Never executed by DataMap."""
import boto3

archive_client = boto3.client("s3")


def archive_meeting(workspace_id, document_id, user_id, meeting_transcript):
    return archive_client.put_object(
        Bucket="cedar-notes-SYNTHETIC-archive",
        Key=workspace_id + "/" + document_id + ".txt",
        Body=meeting_transcript,
        Metadata={"owner": user_id},
    )
