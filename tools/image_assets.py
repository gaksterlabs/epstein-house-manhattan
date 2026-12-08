"""Validate original clipboard/upload images before persisting any bytes."""
import base64
import io
import warnings

from PIL import Image, ImageOps


MAX_IMAGE_BYTES = 16 * 1024 * 1024
FORMATS = {'PNG': ('png', 'image/png'), 'JPEG': ('jpg', 'image/jpeg'), 'WEBP': ('webp', 'image/webp')}


def decode_image(body):
    encoded = body.get('image_base64')
    if not isinstance(encoded, str) or len(encoded) > (MAX_IMAGE_BYTES + 2) // 3 * 4:
        raise ValueError('Choose a PNG, JPEG or WebP image up to 16 MiB')
    try:
        original = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise ValueError('Invalid image encoding') from exc
    if not original or len(original) > MAX_IMAGE_BYTES:
        raise ValueError('Choose an image up to 16 MiB')
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(original)) as image:
            if image.format not in FORMATS or getattr(image, 'n_frames', 1) != 1:
                raise ValueError('Choose a still PNG, JPEG or WebP image')
            extension, media_type = FORMATS[image.format]
            image.load()
            width, height = ImageOps.exif_transpose(image).size
    return original, extension, media_type, width, height
