import os
import json
import csv
import math
import re
import cv2
from datetime import datetime

from image_downloading import download_image

file_dir = os.path.dirname(__file__)
prefs_path = os.path.join(file_dir, 'preferences.json')
default_prefs = {
        'url': 'https://mt.google.com/vt/lyrs=s&x={x}&y={y}&z={z}',
        'tile_size': 256,
        'channels': 3,
        'dir': os.path.join(file_dir, 'images'),
        'headers': {
            'cache-control': 'max-age=0',
            'sec-ch-ua': '" Not A;Brand";v="99", "Chromium";v="99", "Google Chrome";v="99"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'document',
            'sec-fetch-mode': 'navigate',
            'sec-fetch-site': 'none',
            'sec-fetch-user': '?1',
            'upgrade-insecure-requests': '1',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/99.0.4844.82 Safari/537.36'
        },
        'tl': '',
        'br': '',
        'zoom': ''
    }


def take_input(messages):
    inputs = []
    print('Enter "r" to reset or "q" to exit.')
    for message in messages:
        inp = input(message)
        if inp == 'q' or inp == 'Q':
            return None
        if inp == 'r' or inp == 'R':
            return take_input(messages)
        inputs.append(inp)
    return inputs


def bounding_box(lat, lon, size_m):
    """
    Compute bounding box coordinates (top-left, bottom-right) around a point.

    Args:
        lat (float): Center latitude in degrees
        lon (float): Center longitude in degrees
        size_m (float): Box side size in meters

    Returns:
        (lat1, lon1), (lat2, lon2): top-left (NW), bottom-right (SE)
    """
    # meters per degree
    meters_per_deg_lat = 111_320
    meters_per_deg_lon = 111_320 * math.cos(math.radians(lat))

    # convert meters to degrees
    dlat = size_m / meters_per_deg_lat
    dlon = size_m / meters_per_deg_lon

    # top-left (north-west)
    lat1 = lat + dlat / 2
    lon1 = lon - dlon / 2

    # bottom-right (south-east)
    lat2 = lat - dlat / 2
    lon2 = lon + dlon / 2

    return (lat1, lon1), (lat2, lon2)


def run():
    with open(os.path.join(file_dir, 'preferences.json'), 'r', encoding='utf-8') as f:
        prefs = json.load(f)

    if not os.path.isdir(prefs['dir']):
        os.mkdir(prefs['dir'])

    channels = int(prefs['channels'])
    tile_size = int(prefs['tile_size'])

    if prefs.get('batch'):
        # Batch download. Single coordinates, calculate appropiate tl & br
        # Then put circle on the middle.
        with open(prefs['batch'], newline='', encoding='utf-8') as batch_file:
            reader = csv.DictReader(batch_file)
            for row in reader:
                lat = float(row['latitude'])
                lon = float(row['longitude'])
                size_m = int(prefs.get('size') or 100) # in meter
                (lat1, lon1), (lat2, lon2) =  bounding_box(lat, lon, size_m)

                name = row['name']
                zoom = int(row['zoom'])

                img = download_image(lat1, lon1, lat2, lon2, zoom, prefs['url'],
                    prefs['headers'], tile_size, channels)

                # Draw transparent red circle in the middle
                if bool(prefs.get('circle')):
                    radius = int(prefs.get('radius') or 50) # in pixel
                    thickness = int(prefs.get('thickness') or 3) # -1 for filled circle
                    alpha = float(prefs.get('alpha') or 0.3)
                    h, w = img.shape[:2]
                    center = (w//2, h//2)
                    overlay = img.copy()
                    cv2.circle(overlay, center, radius, (0, 0, 255), thickness)
                    img = cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0)

                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                file_name = f'{name}_{timestamp}.jpg'
                cv2.imwrite(os.path.join(prefs['dir'], file_name), img)
                print(f'Saved as {file_name}')
    else:
        # Traditional single download, tl & br coordinates is form preferences.json or user input
        if (prefs['tl'] == '') or (prefs['br'] == '') or (prefs['zoom'] == ''):
            messages = ['Top-left corner: ', 'Bottom-right corner: ', 'Zoom level: ']
            inputs = take_input(messages)
            if inputs is None:
                return
            else:
                prefs['tl'], prefs['br'], prefs['zoom'] = inputs

        lat1, lon1 = re.findall(r'[+-]?\d*\.\d+|d+', prefs['tl'])
        lat2, lon2 = re.findall(r'[+-]?\d*\.\d+|d+', prefs['br'])

        zoom = int(prefs['zoom'])
        lat1 = float(lat1)
        lon1 = float(lon1)
        lat2 = float(lat2)
        lon2 = float(lon2)

        img = download_image(lat1, lon1, lat2, lon2, zoom, prefs['url'],
            prefs['headers'], tile_size, channels)

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        file_name = f'img_{timestamp}.png'
        cv2.imwrite(os.path.join(prefs['dir'], file_name), img)
        print(f'Saved as {file_name}')


if os.path.isfile(prefs_path):
    run()
else:
    with open(prefs_path, 'w', encoding='utf-8') as f:
        json.dump(default_prefs, f, indent=2, ensure_ascii=False)

    print(f'Preferences file created in {prefs_path}')
