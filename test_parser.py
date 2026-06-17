import unittest
from xml_parser import extract_nfe_data
import os

class TestXmlParser(unittest.TestCase):
    def test_extract_nfe_data(self):
        # O arquivo entradas/teste_nfe.xml foi criado anteriormente
        data = extract_nfe_data('entradas/teste_nfe.xml')
        self.assertIsNotNone(data)
        self.assertEqual(data['chave'], '41230112345678000190550010000000011234567890')
        self.assertEqual(data['cnpj'], '12345678000190')
        self.assertEqual(data['modelo'], '55')

if __name__ == '__main__':
    unittest.main()
