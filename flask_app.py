import requests
import re
from flask import Flask, request, render_template_string

app = Flask(__name__)

# دیاریکردنی زۆرترین قەبارەی فایل بۆ ٥٠ مێگابایت (50MB)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

# دیزاینی لاپەڕەکە بە زیادکردنی ئەنیمەیشنی لۆدینگ (Loading Animation)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ku" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>گۆڕینی فایل بۆ لینک | Image2Url</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f6f9; margin: 0; padding: 40px; text-align: center; color: #333; }
        .container { max-width: 550px; background: white; padding: 40px; border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.05); margin: 0 auto; }
        h2 { color: #2c3e50; margin-bottom: 10px; font-size: 24px; }
        p { color: #7f8c8d; font-size: 14px; margin-bottom: 30px; }
        input[type="file"] { display: none; }
        .custom-file-upload { border: 2px dashed #3498db; color: #3498db; padding: 25px; border-radius: 10px; cursor: pointer; display: inline-block; margin-bottom: 25px; font-weight: bold; transition: 0.3s; width: 85%; background: #fafbfc; }
        .custom-file-upload:hover { background: #f0f7fe; border-color: #2980b9; }
        
        /* ستایلی دوگمەی ناردن */
        .btn-submit { background-color: #2ecc71; color: white; border: none; padding: 15px 25px; font-size: 16px; border-radius: 8px; cursor: pointer; font-weight: bold; width: 100%; transition: 0.3s; box-shadow: 0 4px 12px rgba(46,204,113,0.2); display: inline-flex; align-items: center; justify-content: center; gap: 10px; }
        .btn-submit:hover { background-color: #27ae60; transform: translateY(-1px); }
        .btn-submit:disabled { background-color: #bdc3c7; cursor: not-allowed; box-shadow: none; }

        /* ئەنیمەیشنی لۆدینگ (بازنەی خولاوە) */
        .spinner { width: 20px; height: 20px; border: 3px solid #ffffff; border-radius: 50%; border-top-color: transparent; animate: spin 1s linear infinite; display: none; }
        @keyframes spin { to { transform: rotate(360deg); } }

        .result { margin-top: 30px; padding: 20px; background: #e8f8f5; border-right: 6px solid #2ecc71; border-radius: 8px; text-align: right; }
        .error { margin-top: 30px; padding: 20px; background: #fadbd8; border-right: 6px solid #e74c3c; border-radius: 8px; text-align: right; }
        .link-box { background: #ffffff; padding: 12px; border: 1px solid #dcdde1; border-radius: 6px; font-family: monospace; word-break: break-all; margin-top: 12px; text-align: left; display: block; color: #2980b9; text-decoration: none; font-size: 14px; font-weight: bold; }
        .link-box:hover { background: #f8f9fa; border-color: #3498db; }
    </style>
</head>
<body>
    <div class="container">
        <h2>سیستمی پرۆفیشناڵی گۆڕینی فایل بۆ لینک</h2>
        <p>فایلی MP3 یان ڤیدیۆ لێرە دابنێ بۆ ئەوەی ڕاستەوخۆ ببێتە لینک (ماکسیمم ٥٠ مێگابایت).</p>
        
        <form id="uploadForm" method="post" enctype="multipart/form-data">
            <label class="custom-file-upload">
                <input type="file" name="file" accept="audio/*,video/*" required/>
                <span id="uploadText">📁 کلیک لێرە بکە بۆ هەڵبژاردنی فایلەکەت</span>
            </label>
            <br>
            <button type="submit" id="submitBtn" class="btn-submit">
                <div id="loader" class="spinner"></div>
                <span id="btnText">🚀 ناردن و دروستکردنی لینک</span>
            </button>
        </form>

        {% if file_url %}
        <div class="result">
            <strong style="color: #27ae60;">✓ بە سەرکەوتوویی بەستەرەکە دروستکرا:</strong>
            <a href="{{ file_url }}" target="_blank" class="link-box">{{ file_url }}</a>
        </div>
        {% endif %}

        {% if error_msg %}
        <div class="error">
            <strong style="color: #c0392b;">⚠️ کێشەیەک هەیە:</strong>
            <p style="color: #2c3e50; margin: 8px 0 0 0;">{{ error_msg }}</p>
        </div>
        {% endif %}
    </div>
    
    <script>
        // پیشاندانی ناوی فایل دوای هەڵبژاردن
        document.querySelector('input[type="file"]').addEventListener('change', function(e){
            if(e.target.files.length > 0) {
                var fileName = e.target.files[0].name;
                document.getElementById('uploadText').innerHTML = "✓ هەڵبژێردرا: " + fileName;
            }
        });

        // چالاککردنی نیشانەی بارکردن (Loading) لە کاتی کلیک کردن
        document.getElementById('uploadForm').addEventListener('submit', function() {
            var btn = document.getElementById('submitBtn');
            var loader = document.getElementById('loader');
            var btnText = document.getElementById('btnText');

            btn.disabled = true; // ناچالاککردنی دوگمەکە تا دووبارە کلیک لێ نەکرێتەوە
            loader.style.display = 'block'; // پیشاندانی بازنە خولاوەکە
            btnText.innerHTML = "تکایە چاوەڕوان بە... فایلەکە باردەکرێت"; // گۆڕینی دەقی دوگمەکە
        });
    </script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def main_uploader():
    file_url = None
    error_msg = None
    
    if request.method == 'POST':
        if 'file' not in request.files:
            error_msg = "تکایە سەرەتا فایلێک هەڵبژێره."
            return render_template_string(HTML_TEMPLATE, error_msg=error_msg)
            
        file = request.files['file']
        if file.filename == '':
            error_msg = "ناوی فایلەکە نادروستە."
            return render_template_string(HTML_TEMPLATE, error_msg=error_msg)

        try:
            payload = {'file': (file.filename, file.stream, file.mimetype)}
            response = requests.post("https://www.image2url.com/video-to-url", files=payload, timeout=120)
            
            if response.status_code == 200:
                links = re.findall(r'href=[\'"]?([^\'" >]+)', response.text)
                for link in links:
                    if "image2url.com/" in link and ("audio-preview" in link or "video" in link or "r2/" in link):
                        file_url = link
                        break
                
                if not file_url:
                    error_msg = "فایلەکە نێردرا، بەڵام نەتوانرا لینکەکە بخوێنرێتەوە. تکایە دووبارە هەوڵ بدەرەوە."
            else:
                error_msg = f"ماڵپەڕی سەرەکی وەڵامی نەدایەوە. کۆدی خەتا: {response.status_code}"
                
        except Exception as e:
            error_msg = "پەیوەندی لەگەڵ ماڵپەڕی دەرەکی پچڕا. دڵنیابەرەوە کە داوای لێبووردنت (Whitelist) لە PythonAnywhere کردووە بۆ دۆمەینی image2url.com."

    return render_template_string(HTML_TEMPLATE, file_url=file_url, error_msg=error_msg)

if __name__ == '__main__':
    app.run(debug=True)