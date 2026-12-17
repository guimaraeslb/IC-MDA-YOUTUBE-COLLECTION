import requests
import pandas as pd
import get_videos_content
from dotenv import load_dotenv
import os
from datetime import datetime
from langdetect import detect

load_dotenv(override=True)

# Carrega a lista de chaves do .env
API_KEYS = [k.strip() for k in os.getenv("YOUTUBE_API_KEYS", "").split(',') if k.strip()]
current_key_index = 0

# Lista global que vai acumular TODOS os vídeos da coleta inteira
videos_info = []

def get_current_api_key():
    global current_key_index
    if current_key_index < len(API_KEYS):
        return API_KEYS[current_key_index]
    return None

def rotate_api_key():
    global current_key_index
    current_key_index += 1
    if current_key_index < len(API_KEYS):
        print(f"⚠️ Cota atingida! Alternando para a chave {current_key_index + 1} de {len(API_KEYS)}...")
        return True
    return False

def make_youtube_request(url, params):
    while True:
        api_key = get_current_api_key()
        if not api_key:
            print("❌ Todas as chaves de API disponíveis atingiram o limite de cota!")
            return None

        params["key"] = api_key
        try:
            response = requests.get(url, params, verify=False)
            res_json = response.json()

            if "items" in res_json:
                return res_json["items"]
            elif "error" in res_json:
                error_msg = res_json["error"].get("message", "Erro desconhecido")
                print(f"⚠️ Erro na chave atual (Índice {current_key_index}): {error_msg}")
                if not rotate_api_key():
                    return None
            else:
                if not rotate_api_key():
                    return None
        except Exception as e:
            print(f"⚠️ Erro inesperado na requisição: {e}")
            if not rotate_api_key():
                return None

def create_csv_file(videos_info):
    if not videos_info:
        print("⚠️ Nenhum vídeo foi coletado para gerar o CSV.")
        return
    df = pd.DataFrame(videos_info)
    df.to_csv("dados.csv", index=False)
    print(f"\n💾 Arquivo 'dados.csv' gerado com sucesso! Total de registros: {len(videos_info)}")

def get_formatted_date(original_date):
    date = datetime.fromisoformat(original_date.replace('Z', '+00:00'))
    return date.strftime('%d-%m-%Y %H:%M:%S')

def add_post_to_video_list(video_info, query, collected_by):
    video = {
        'video_title': video_info["snippet"]['title'],
        'post_description': video_info["snippet"]['description'],
        'post_published_at': get_formatted_date(video_info["snippet"]['publishedAt']),
        'video_channel_id': video_info["snippet"]['channelId'],
        'post_original_id': video_info["id"]['videoId'],
        'post_author_username': '',
        'video_views_count': '',
        'post_likes_count': '',
        'post_comments_count': '',
        'post_shares_count': '',
        'collectionDate': get_formatted_date(str(datetime.now())),
        'post_url': '',
        'post_hashtags': '',
        'post_query': '',
        'post_validation_status': 'VALID'
    }

    video_stats = get_videos_content.get_video_stats(
        video["post_original_id"], 
        make_request_func=make_youtube_request
    )
    video_specific_infos = get_videos_content.get_video_specific_infos(
        video["post_original_id"], 
        make_request_func=make_youtube_request
    )

    video['post_author_username'] = video_specific_infos.get("channelTitle", "")
    video['video_views_count'] = video_stats.get("viewCount", "")
    video['post_likes_count'] = video_stats.get("likeCount", "")
    video['post_comments_count'] = video_stats.get("commentCount", "")
    video['post_url'] = "https://www.youtube.com/watch?v=" + video['post_original_id']
    video['post_hashtags'] = video_specific_infos.get("tags", "")
    video['post_query'] = "termos: " + query if (collected_by == "termos") else "perfis: " + video["post_author_username"]

    videos_info.append(video)

def coletar_por_termos():
    url = os.getenv("URL_SEARCH")
    search_terms = [t.strip() for t in os.getenv("YOUTUBE_SEARCH_TERMS", "").split(',') if t.strip()]

    print(f"\n🔍 Iniciando coleta por {len(search_terms)} termos...")
    for term in search_terms:
        params = {
            "part": "snippet", 
            "order": "relevance",
            "publishedAfter": os.getenv("DATE_RANGE_START"), 
            "publishedBefore": os.getenv("DATE_RANGE_END"),
            "q": term, 
            "type": "video", 
            "maxResults": 400, 
            "relevanceLanguage": "pt", 
            "regionCode": 'BR'
        }
        
        data = make_youtube_request(url, params)
        if data is None:
            print("⚠️ Coleta por termos interrompida por falta de chaves.")
            break

        for video_info in data:
            try:
                title = video_info["snippet"]['title']
                if detect(title) != "pt" or "&" in title:
                    continue
            except Exception:
                print("Erro ao detectar idioma do vídeo:", video_info["snippet"]["title"])
            else:
                add_post_to_video_list(video_info, term, "termos")

def coletar_por_perfis():
    url = os.getenv("URL_SEARCH")
    channel_ids = [c.strip() for c in os.getenv("YOUTUBE_CHANNEL_IDS", "").split(',') if c.strip()]

    print(f"\n📺 Iniciando coleta por {len(channel_ids)} canais...")
    for channel_id in channel_ids:
        params = {
            "part": "snippet", 
            "order": "relevance",
            "channelId": channel_id, 
            "publishedAfter": os.getenv("DATE_RANGE_START"), 
            "publishedBefore": os.getenv("DATE_RANGE_END"),
            "type": "video", 
            "maxResults": 400, 
            "relevanceLanguage": "pt", 
            "regionCode": 'BR'
        }
        
        data = make_youtube_request(url, params)
        if data is None:
            print("⚠️ Coleta por perfis interrompida por falta de chaves.")
            break

        for video_info in data:
            try:
                title = video_info["snippet"]['title']
                if detect(title) != "pt" or "&" in title:
                    continue
            except Exception:
                print("Erro ao detectar idioma do vídeo:", video_info["snippet"]["title"])
            else:
                add_post_to_video_list(video_info, channel_id, "perfis")

def main():
    if not API_KEYS:
        print("❌ Nenhuma chave encontrada em YOUTUBE_API_KEYS no arquivo .env")
        return

    # 1. Executa a coleta dos termos (se houver no .env)
    if os.getenv("YOUTUBE_SEARCH_TERMS"):
        coletar_por_termos()

    # 2. Executa a coleta dos perfis (se houver no .env)
    if os.getenv("YOUTUBE_CHANNEL_IDS"):
        coletar_por_perfis()

    # 3. Gera o CSV uma única vez ao final com tudo o que foi acumulado
    create_csv_file(videos_info)

main()