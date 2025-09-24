document.addEventListener('DOMContentLoaded', function() {
    chrome.tabs.query({ active: true, currentWindow: true }, function(tabs) {
        const currentTab = tabs[0];
        const url = currentTab.url;
        const resultDiv = document.getElementById('result');
        const detailsLink = document.getElementById('details-link');

        if (!url || !url.startsWith('http')) {
            resultDiv.innerHTML = '<p>このページは分析できません。</p>';
        return;
        }

        const apiUrl = `http://127.0.0.1:5000/api/analyze?url=${encodeURIComponent(url)}`;
    
        fetch(apiUrl)
        .then(response => {
            if (!response.ok) throw new Error('Network response was not ok');
            return response.json();
        })
        .then(data => {
            if (data.error) {
                resultDiv.innerHTML = `<p>エラー: ${data.error}</p>`;
            } else {
        const site = data.site_reliability;
        const content = data.content_analysis;
        const evaluationIcons = {
            '信頼': '✅',
            '注意': '⚠️',
            '危険': '🚨'
        };
        
        resultDiv.innerHTML = `
            <div>
                <p class="section-title">サイト信頼性分析</p>
                <p class="comment">${site.comment}</p>
                <button data-icon="${evaluationIcons[site.evaluation] || '❔'}" class="modal-opener button-reset score score-${site.evaluation}">${site.score} / 100</button>
            </div>
            <hr>
            <div>
                <p class="section-title">コンテンツ分析</p>
                <p class="comment">${content.comment}</p>
                <button data-icon="${evaluationIcons[content.overall] || '❔'}" class="modal-opener button-reset evaluation evaluation-${content.overall}">${content.overall}</button>
            </div>
            <div id="overlay"></div>
            <div id="modal-content"></div>
        `;
        
        const reportUrl = `http://127.0.0.1:5000/result?url=${encodeURIComponent(url)}`;
        detailsLink.href = reportUrl;
        detailsLink.style.display = 'inline-block';
        
        const openButtons = document.querySelectorAll('.modal-opener');
        const modal = document.getElementById('modal-content');
        const overlay = document.getElementById('overlay');

        if (openButtons.length > 0 && modal && overlay) {
            openButtons.forEach(button => {
                button.addEventListener('click', () => {
                    const icon = button.dataset.icon;
                    
                    modal.textContent = icon;
                    modal.classList.add('is-visible');
                    overlay.classList.add('is-visible');
                    
                    setTimeout(() => {
                        modal.classList.remove('is-visible');
                        overlay.classList.remove('is-visible');
                    }, 1000);
                });
            });
        }
    }
})
        .catch(error => {
            console.error('Error:', error);
            resultDiv.innerHTML = '<p style="color: red;">分析サーバーに接続できません。<br>Flaskサーバーを起動してください。</p>';
        });
    });
});