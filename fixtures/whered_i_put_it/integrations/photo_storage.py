"""Reference photo storage adapter. Not imported by the offline demo."""
from azure.storage.blob import BlobClient


def save_box_photo(box_id, owner_user_id, photo_content):
    blob = BlobClient.from_connection_string(
        'FAKE_STORAGE_CONNECTION_STRING',
        container_name='moving-box-photos',
        blob_name=box_id + '.jpg',
    )
    blob.upload_blob(
        photo_content,
        overwrite=True,
        metadata={'box_id': box_id, 'owner_user_id': owner_user_id},
    )
    return blob.url
