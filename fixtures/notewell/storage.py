import boto3

s3 = boto3.client("s3")


def save_transcript(user_id, transcript_text):
    return s3.put_object(
        Bucket="notewell-FAKE-demo",
        Key=user_id + ".txt",
        Body=transcript_text,
    )
