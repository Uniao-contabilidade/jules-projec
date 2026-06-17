import os
import xml.etree.ElementTree as ET
import re

def extract_nfe_data(xml_path):
    """
    Extrai dados de um arquivo XML de NF-e.
    Retorna um dicionário com chave, cnpj e modelo ou None se inválido.
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        # O namespace da NF-e geralmente é http://www.portalfiscal.inf.br/nfe
        ns = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}

        # Tenta encontrar infNFe lidando com namespaces
        # Se o root já for infNFe ou NFe ou nfeProc
        infNFe = root.find('.//nfe:infNFe', ns)
        if infNFe is None:
            # Tenta sem namespace
            infNFe = root.find('.//infNFe')

        if infNFe is None and root.tag.endswith('infNFe'):
            infNFe = root

        if infNFe is not None:
            chave = infNFe.attrib.get('Id', '')
            # Remove o prefixo 'NFe' da chave se existir
            chave = re.sub(r'^NFe', '', chave)

            # Helper para buscar sub-elementos com ou sem namespace
            def find_elem(parent, tag):
                res = parent.find(f'nfe:{tag}', ns)
                if res is None:
                    res = parent.find(tag)
                return res

            emit = find_elem(infNFe, 'emit')
            cnpj = ''
            if emit is not None:
                cnpj_elem = find_elem(emit, 'CNPJ')
                if cnpj_elem is not None:
                    cnpj = cnpj_elem.text

            ide = find_elem(infNFe, 'ide')
            modelo = ''
            if ide is not None:
                mod_elem = find_elem(ide, 'mod')
                if mod_elem is not None:
                    modelo = mod_elem.text

            return {
                'chave': chave,
                'cnpj': cnpj,
                'modelo': modelo,
                'arquivo': os.path.basename(xml_path)
            }
    except Exception as e:
        print(f"Erro ao processar {xml_path}: {e}")
        return None

def list_xml_files(directory):
    """Lista todos os arquivos .xml em um diretório."""
    if not os.path.exists(directory):
        return []
    return [os.path.join(directory, f) for f in os.listdir(directory) if f.lower().endswith('.xml')]
