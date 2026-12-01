"""Read-only parser for Mark Express AWB XML API, for offline QA only."""
import base64
import binascii
import xml.etree.ElementTree as ET

MAX_XML_BYTES = 2_000_000
MAX_IMAGE_BYTES = 10_000_000

def _parse(payload, expected_root):
    if not isinstance(payload, (bytes, bytearray)) or not payload or len(payload) > MAX_XML_BYTES:
        raise ValueError('Invalid XML payload size')
    upper = bytes(payload).upper()
    if b'<!DOCTYPE' in upper or b'<!ENTITY' in upper:
        raise ValueError('DTD/entities forbidden')
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise ValueError('Invalid XML') from exc
    if root.tag != expected_root:
        raise ValueError('Unexpected XML response')
    return root

def parse_tracking(payload, requested_awb):
    root = _parse(payload, 'TrackResult')
    if not requested_awb or root.findtext('AWBNo') != requested_awb:
        raise ValueError('AWB number mismatch')
    booking = root.find('BookingData')
    if booking is None or booking.get('AWBNo') != requested_awb:
        raise ValueError('Missing/mismatched booking')
    proof = root.find('DeliveryProof')
    return {
        'awb': requested_awb,
        'booking': dict(booking.attrib),
        'scans': [dict(el.attrib) for el in root.findall('TrackData')],
        'delivery': [dict(el.attrib) for el in root.findall('DeliveryData')],
        'final_status': dict(root.find('FinalStatus').attrib) if root.find('FinalStatus') is not None else None,
        'proof_ids': {k: proof.get(k) or None for k in ('PODImgID', 'DRSImgID', 'DigitalSignImgID')} if proof is not None else {},
    }

def parse_jpeg_proof(payload):
    root = _parse(payload, 'DeliveryProof')
    result = root.find('Result')
    if result is None or result.get('Description') != 'SUCCEED':
        raise ValueError('Proof retrieval failed')
    image = root.find('ImgData')
    encoded = image.get('Img') if image is not None else None
    if not encoded or len(encoded) > (MAX_IMAGE_BYTES * 4 // 3) + 16:
        raise ValueError('Missing or oversized image')
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError('Invalid base64 image') from exc
    if len(raw) > MAX_IMAGE_BYTES or not (raw.startswith(b'\xff\xd8\xff') and raw.endswith(b'\xff\xd9')):
        raise ValueError('Invalid JPEG image')
    return raw
