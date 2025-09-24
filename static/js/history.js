// ページのHTMLがすべて読み込まれたら、この中の処理を開始
document.addEventListener('DOMContentLoaded', function() {
    
    // localStorageに保存するときのキー名と、保存する最大件数
    const HISTORY_KEY = 'fathom_url_history';
    const MAX_HISTORY_COUNT = 10;

    // HTMLから必要な部品を取得
    const urlInput = document.getElementById('url');
    const urlDatalist = document.getElementById('url_history');
    const form = document.querySelector('form');

    /**
     * ブラウザに保存された履歴を読み込んで、入力候補として表示する関数
     */
    function loadHistory() {
        // localStorageから履歴データを取得（なければ空の配列）
        const history = JSON.parse(localStorage.getItem(HISTORY_KEY)) || [];
        
        // 既存の候補を一旦空にする
        urlDatalist.innerHTML = '';
        
        // 履歴の一つ一つを、<option>タグとしてdatalistに追加していく
        history.forEach(url => {
            const option = document.createElement('option');
            option.value = url;
            urlDatalist.appendChild(option);
        });
    }

    /**
     * 新しいURLを履歴に保存する関数
     * @param {string} url - 保存するURL
     */
    function saveToHistory(url) {
        if (!url) return; // URLが空なら何もしない

        let history = JSON.parse(localStorage.getItem(HISTORY_KEY)) || [];
        
        // 履歴に同じURLがすでにあれば、一旦削除する（重複を防ぎ、最新の位置に移動させるため）
        const index = history.indexOf(url);
        if (index > -1) {
            history.splice(index, 1);
        }

        // 新しいURLを履歴の先頭に追加
        history.unshift(url);

        // 履歴が最大件数を超えたら、一番古いものを削除
        if (history.length > MAX_HISTORY_COUNT) {
            history.pop();
        }

        // 更新した履歴をlocalStorageに保存
        localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
    }

    // フォームが送信されたときに、入力されたURLを履歴に保存する
    if (form) {
        form.addEventListener('submit', function() {
            saveToHistory(urlInput.value);
        });
    }

    // ページが読み込まれたときに、履歴を表示する
    loadHistory();
});
