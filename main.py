import os
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from xml_parser import list_xml_files, extract_nfe_data
from sefaz_service import SefazService

def main():
    print("="*50)
    print("Validador de NF-e via SEFAZ Webservice")
    print("="*50)

    # Carregar configurações
    load_dotenv()
    pfx_path = os.getenv("CERTIFICADO_PATH")
    pfx_password = os.getenv("CERTIFICADO_SENHA")

    if not pfx_path or not pfx_password:
        print("Erro: CERTIFICADO_PATH ou CERTIFICADO_SENHA não configurados no arquivo .env")
        return

    if not os.path.exists(pfx_path):
        print(f"Erro: Arquivo do certificado não encontrado em: {pfx_path}")
        return

    # Escolha de ambiente
    while True:
        choice = input("Escolha o ambiente (1 - Produção, 2 - Homologação): ").strip()
        if choice == '1':
            ambiente = 'producao'
            break
        elif choice == '2':
            ambiente = 'homologacao'
            break
        else:
            print("Opção inválida.")

    # Inicializar serviço SEFAZ
    sefaz = SefazService(pfx_path, pfx_password, ambiente)

    # Listar XMLs
    xml_dir = 'entradas'
    files = list_xml_files(xml_dir)
    if not files:
        print(f"Nenhum arquivo XML encontrado na pasta '{xml_dir}'.")
        return

    print(f"Encontrados {len(files)} arquivos para processar.")

    resultados = []

    for xml_path in files:
        filename = os.path.basename(xml_path)
        print(f"Processando: {filename}...", end=" ", flush=True)

        data = extract_nfe_data(xml_path)
        if not data:
            print("ERRO (XML Inválido)")
            resultados.append({
                "Arquivo": filename,
                "Chave": "",
                "Status": "Erro na leitura do XML",
                "Motivo": "Arquivo não é uma NF-e válida ou está corrompido",
                "Protocolo": "",
                "CNPJ Emitente": "",
                "Data Consulta": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            })
            continue

        if data['modelo'] != '55':
            print(f"IGNORADO (Modelo {data['modelo']})")
            resultados.append({
                "Arquivo": filename,
                "Chave": data['chave'],
                "Status": "Ignorado",
                "Motivo": f"Modelo {data['modelo']} não suportado (apenas 55)",
                "Protocolo": "",
                "CNPJ Emitente": data['cnpj'],
                "Data Consulta": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            })
            continue

        # Consultar SEFAZ
        resp = sefaz.consultar_status(data['chave'])

        if "erro" in resp:
            print(f"ERRO ({resp['erro']})")
            resultados.append({
                "Arquivo": filename,
                "Chave": data['chave'],
                "Status": "Erro na consulta",
                "Motivo": resp['erro'],
                "Protocolo": "",
                "CNPJ Emitente": data['cnpj'],
                "Data Consulta": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            })
        else:
            print(f"OK ({resp['status_code']})")
            resultados.append({
                "Arquivo": filename,
                "Chave": data['chave'],
                "Status": resp['status_code'],
                "Motivo": resp['status_desc'],
                "Protocolo": resp['protocolo'],
                "CNPJ Emitente": data['cnpj'],
                "Data Consulta": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            })

    # Gerar Excel
    if resultados:
        df = pd.DataFrame(resultados)
        output_dir = 'saidas'
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(output_dir, f"resultado_validacao_{timestamp}.xlsx")

        df.to_excel(output_path, index=False)
        print("="*50)
        print(f"Processamento concluído!")
        print(f"Relatório gerado: {output_path}")
        print("="*50)

if __name__ == "__main__":
    main()
