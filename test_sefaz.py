import unittest
from unittest.mock import MagicMock, patch
from sefaz_service import SefazService
from lxml import etree

class TestSefazService(unittest.TestCase):
    def setUp(self):
        # Usando caminhos fictícios pois vamos mockar o client
        self.sefaz = SefazService("cert.pfx", "senha", "homologacao")

    @patch('sefaz_service.Client')
    @patch('sefaz_service.Pkcs12Adapter')
    def test_consultar_status_mock(self, mock_adapter, mock_client):
        # Mock do retorno do Zeep
        mock_response = MagicMock()

        # Simulando resposta XML da SEFAZ
        xml_retorno = """
        <retConsSitNFe xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
            <tpAmb>2</tpAmb>
            <verAplic>PR-v4_0_0</verAplic>
            <cStat>100</cStat>
            <xMotivo>Autorizado o uso da NF-e</xMotivo>
            <cUF>41</cUF>
            <dhRecbto>2023-01-01T10:00:00-03:00</dhRecbto>
            <chNFe>41230112345678000190550010000000011234567890</chNFe>
            <protNFe versao="4.00">
                <infProt>
                    <tpAmb>2</tpAmb>
                    <verAplic>PR-v4_0_0</verAplic>
                    <chNFe>41230112345678000190550010000000011234567890</chNFe>
                    <dhRecbto>2023-01-01T10:00:00-03:00</dhRecbto>
                    <nProt>141230000000001</nProt>
                    <digVal>abc123def456</digVal>
                    <cStat>100</cStat>
                    <xMotivo>Autorizado o uso da NF-e</xMotivo>
                </infProt>
            </protNFe>
        </retConsSitNFe>
        """
        mock_response._value_1 = etree.fromstring(xml_retorno)

        # Configurar o mock do client
        instance = mock_client.return_value
        instance.service.nfeConsultaNF.return_value = mock_response

        # Testar a consulta
        resultado = self.sefaz.consultar_status("41230112345678000190550010000000011234567890")

        self.assertEqual(resultado['status_code'], '100')
        self.assertEqual(resultado['status_desc'], 'Autorizado o uso da NF-e')
        self.assertEqual(resultado['protocolo'], '141230000000001')

if __name__ == '__main__':
    unittest.main()
