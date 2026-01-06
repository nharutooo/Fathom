import time
from django.conf import settings
from .logic import load_trusted_cas_from_allcerts, load_trusted_domains

# データが読み込まれたかどうかの目印
ALL_INCLUDED_CAS = None
DOMAIN_DATA = None

def load_data():
    global ALL_INCLUDED_CAS, DOMAIN_DATA
    
    # 1. データフォルダのパスを決定
    # (BASE_DIRは 'fathom_backend' フォルダを指すので、
    #  .parent で親('Fathomのコピー')に戻り、'data' を指定)
    DATA_DIR = settings.BASE_DIR.parent / 'data'
    
    ca_file_path = DATA_DIR / 'AllCertificateRecordsReport.csv'
    domain_file_path = DATA_DIR / 'trusted_domains.csv'
    
    start_time = time.time()
    
    # 2. データを読み込む
    ALL_INCLUDED_CAS = load_trusted_cas_from_allcerts(ca_file_path)
    DOMAIN_DATA = load_trusted_domains(domain_file_path)
    
    end_time = time.time()

# このファイルがDjango起動時に読み込まれたら、load_data() を実行する
load_data()