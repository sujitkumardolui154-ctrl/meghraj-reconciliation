import base64
import unittest
from awb_contract import parse_tracking, parse_jpeg_proof

AWB = 'QA12345'
TRACK = b'''<TrackResult><AWBNo>QA12345</AWBNo><BookingData AWBNo="QA12345" AWBFrom="KOLKATA" AWBTo="HOWRAH"/><TrackData OpType="IN-Scan" OpDate="01/12/26"/><DeliveryData OpType="DRS"/><DeliveryProof DRSImgID="drs1" PODImgID="pod1" DigitalSignImgID="sig1"/><FinalStatus Description="DELIVERED"/></TrackResult>'''
JPEG = b'\xff\xd8\xff' + b'photo' + b'\xff\xd9'

class ContractTests(unittest.TestCase):
    def test_tracking(self):
        result = parse_tracking(TRACK, AWB)
        self.assertEqual(result['proof_ids']['PODImgID'], 'pod1')
        self.assertEqual(len(result['scans']), 1)
        self.assertEqual(result['final_status']['Description'], 'DELIVERED')

    def test_awb_mismatch(self):
        with self.assertRaises(ValueError): parse_tracking(TRACK, 'OTHER')

    def test_forbid_dtd(self):
        with self.assertRaises(ValueError): parse_tracking(b'<!DOCTYPE a><TrackResult/>', AWB)

    def test_pod_drs_image(self):
        encoded = base64.b64encode(JPEG).decode()
        payload = f'<DeliveryProof><Result Description="SUCCEED"/><ImgData Img="{encoded}"/></DeliveryProof>'.encode()
        self.assertEqual(parse_jpeg_proof(payload), JPEG)

    def test_proof_failure(self):
        with self.assertRaises(ValueError): parse_jpeg_proof(b'<DeliveryProof><Result Description="FAILED"/></DeliveryProof>')

    def test_malformed_image(self):
        with self.assertRaises(ValueError): parse_jpeg_proof(b'<DeliveryProof><Result Description="SUCCEED"/><ImgData Img="AAAA"/></DeliveryProof>')

if __name__ == '__main__': unittest.main()
