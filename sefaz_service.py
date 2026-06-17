import requests
from requests_pkcs12 import Pkcs12Adapter
from zeep import Client
from zeep.transports import Transport
from lxml import etree
import os

# Mapeamento de UF por código (primeiros 2 dígitos da chave)
UF_CODIGOS = {
    '11': 'RO', '12': 'AC', '13': 'AM', '14': 'RR', '15': 'PA', '16': 'AP', '17': 'TO',
    '21': 'MA', '22': 'PI', '23': 'CE', '24': 'RN', '25': 'PB', '26': 'PE', '27': 'AL', '28': 'SE', '29': 'BA',
    '31': 'MG', '32': 'ES', '33': 'RJ', '35': 'SP',
    '41': 'PR', '42': 'SC', '43': 'RS',
    '50': 'MS', '51': 'MT', '52': 'GO', '53': 'DF'
}

# URLs de Consulta Protocolo (Produção)
URLS_PROD = {
    'PR': 'https://nfe.sefaz.pr.gov.br/nfe/NFeConsultaProtocolo4?wsdl',
    'SP': 'https://nfe.fazenda.sp.gov.br/ws/nfeconsultaprotocolo4.asmx?wsdl',
    'MG': 'https://nfe.fazenda.mg.gov.br/nfe2/services/NFeConsultaProtocolo4?wsdl',
    'RS': 'https://nfe.sefaz.rs.gov.br/ws/NfeConsulta/NfeConsulta4.asmx?wsdl',
    'MS': 'https://nfe.sefaz.ms.gov.br/ws/NFeConsultaProtocolo4?wsdl',
    'MT': 'https://nfe.sefaz.mt.gov.br/nfews/v2/services/NFeConsultaProtocolo4?wsdl',
    'GO': 'https://nfe.sefaz.go.gov.br/nfe/services/NFeConsultaProtocolo4?wsdl',
    'BA': 'https://nfe.sefaz.ba.gov.br/webservices/NFeConsultaProtocolo4/NFeConsultaProtocolo4.asmx?wsdl',
    'SVRS': 'https://nfe.svrs.rs.gov.br/ws/NfeConsulta/NfeConsulta4.asmx?wsdl',
    'SVAN': 'https://nfe.svan.fazenda.mg.gov.br/nfe2/services/NFeConsultaProtocolo4?wsdl'
}

# Estados que usam SVRS
ESTADOS_SVRS = ['AC', 'AL', 'AP', 'DF', 'ES', 'PB', 'PI', 'RJ', 'RN', 'RO', 'RR', 'SC', 'SE', 'TO']
# Estados que usam SVAN
ESTADOS_SVAN = ['MA']

# URLs de Consulta Protocolo (Homologação)
URLS_HOMOLOG = {
    'PR': 'https://homologacao.nfe.sefaz.pr.gov.br/nfe/NFeConsultaProtocolo4?wsdl',
    'SP': 'https://homologacao.nfe.fazenda.sp.gov.br/ws/nfeconsultaprotocolo4.asmx?wsdl',
    'MG': 'https://homologacao.nfe.fazenda.mg.gov.br/nfe2/services/NFeConsultaProtocolo4?wsdl',
    'RS': 'https://homologacao.nfe.sefaz.rs.gov.br/ws/NfeConsulta/NfeConsulta4.asmx?wsdl',
    'MS': 'https://homologacao.nfe.sefaz.ms.gov.br/ws/NFeConsultaProtocolo4?wsdl',
    'MT': 'https://homologacao.nfe.sefaz.mt.gov.br/nfews/v2/services/NFeConsultaProtocolo4?wsdl',
    'GO': 'https://homologacao.nfe.sefaz.go.gov.br/nfe/services/NFeConsultaProtocolo4?wsdl',
    'BA': 'https://homologacao.nfe.sefaz.ba.gov.br/webservices/NFeConsultaProtocolo4/NFeConsultaProtocolo4.asmx?wsdl',
    'SVRS': 'https://nfe-homologacao.svrs.rs.gov.br/ws/NfeConsulta/NfeConsulta4.asmx?wsdl',
    'SVAN': 'https://hom.nfe.svan.fazenda.mg.gov.br/nfe2/services/NFeConsultaProtocolo4?wsdl'
}

class SefazService:
    def __init__(self, pfx_path, password, ambiente='producao'):
        self.pfx_path = pfx_path
        self.password = password
        self.ambiente = ambiente
        self.clients = {}

    def get_url(self, uf):
        urls = URLS_PROD if self.ambiente == 'producao' else URLS_HOMOLOG
        if uf in urls:
            return urls[uf]
        if uf in ESTADOS_SVRS:
            return urls['SVRS']
        if uf in ESTADOS_SVAN:
            return urls['SVAN']
        return None

    def get_client(self, uf):
        if uf in self.clients:
            return self.clients[uf]

        url = self.get_url(uf)
        if not url:
            raise Exception(f"URL não encontrada para UF {uf}")

        session = requests.Session()
        session.mount('https://', Pkcs12Adapter(pkcs12_filename=self.pfx_path, pkcs12_password=self.password))

        # Timeout de 30 segundos
        transport = Transport(session=session, timeout=30)
        client = Client(url, transport=transport)
        self.clients[uf] = client
        return client

    def consultar_status(self, chave):
        uf_cod = chave[:2]
        uf = UF_CODIGOS.get(uf_cod)
        if not uf:
            return {"erro": f"UF desconhecida para o código {uf_cod}"}

        try:
            client = self.get_client(uf)

            tpAmb = '1' if self.ambiente == 'producao' else '2'

            # Payload XML para NFe Consulta Protocolo 4.00
            xml_payload = f"""
            <consSitNFe xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
                <tpAmb>{tpAmb}</tpAmb>
                <xServ>CONSULTAR</xServ>
                <chNFe>{chave}</chNFe>
            </consSitNFe>
            """

            payload_element = etree.fromstring(xml_payload)

            # O nome do método no WSDL para a versão 4.0 costuma ser nfeConsultaNF
            # Vamos tentar chamar dinamicamente.
            response = client.service.nfeConsultaNF(payload_element)

            return self.parse_response(response)

        except Exception as e:
            return {"erro": str(e)}

    def parse_response(self, response):
        try:
            # Se a resposta for um dicionário (Zeep faz isso se o WSDL permitir)
            if isinstance(response, dict):
                return {
                    "status_code": response.get('cStat', ''),
                    "status_desc": response.get('xMotivo', 'Desconhecido'),
                    "protocolo": response.get('protNFe', {}).get('infProt', {}).get('nProt', '') if response.get('protNFe') else ''
                }

            # Se for um objeto Zeep/lxml
            res_elem = response
            if hasattr(response, '_value_1'):
                res_elem = response._value_1

            ns = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}

            def get_text(xpath_query):
                node = res_elem.xpath(xpath_query, namespaces=ns)
                return node[0].text if node and node[0].text else ""

            cStat = get_text('.//nfe:cStat')
            xMotivo = get_text('.//nfe:xMotivo')
            protocolo = get_text('.//nfe:protNFe/nfe:infProt/nfe:nProt')

            return {
                "status_code": cStat,
                "status_desc": xMotivo,
                "protocolo": protocolo
            }
        except Exception as e:
            # Fallback para string do objeto se tudo falhar
            return {
                "erro": f"Erro ao interpretar resposta: {str(e)}",
                "raw": str(response)
            }
