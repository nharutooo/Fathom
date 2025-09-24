// ページのHTMLがすべて読み込まれたら、この中の処理を開始
document.addEventListener('DOMContentLoaded', function() {

    // HTMLから必要な部品を取得
    const modal = document.getElementById('modal');
    const modalText = document.getElementById('modal-text');
    const closeBtn = document.querySelector('.modal .close');

    /**
     * モーダルを開くための関数
     * HTMLのonclickから呼び出せるように、windowオブジェクトに登録する
     * @param {string} contentHTML - モーダルに表示するHTMLコンテンツ
     */
    window.openModal = function(contentHTML) {
        if (!modal || !modalText) return;

        // 1. モーダルに表示する内容を設定
        modalText.innerHTML = contentHTML;

        // 2. まず、モーダルをレイアウト上に表示させる (まだ透明)
        modal.style.display = 'block';
        
        // 3. ほんの少しだけ遅延させてから 'show' クラスを追加する
        //    これにより、ブラウザが display: block を認識してからアニメーションを開始するため、
        //    フェードインが確実に動作する
        setTimeout(function() {
            modal.classList.add('show');
        }, 10); // 10ミリ秒の遅延
    };

    /**
     * モーダルを閉じるための関数
     */
    function closeModal() {
        if (!modal) return;
        
        // 1. 'show' クラスを削除して、フェードアウトのアニメーションを開始
        modal.classList.remove('show');
        
        // 2. アニメーションが終わるのを待ってから、モーダルをレイアウトから消す
        //    この時間はCSSの transition duration (0.3s = 300ms) と合わせる
        setTimeout(function() {
            modal.style.display = 'none';
        }, 300); // 300ミリ秒の遅延
    }

    // --- モーダルを閉じるためのイベント設定 ---

    // 閉じるボタン(×)がクリックされたとき
    if (closeBtn) {
        closeBtn.onclick = function() {
            closeModal();
        };
    }

    // モーダルの外側の暗い背景がクリックされたとき
    window.onclick = function(event) {
        if (event.target == modal) {
            closeModal();
        }
    };

    // Escapeキーが押されたとき
    document.addEventListener('keydown', function(event) {
        if (event.key === "Escape" && modal.style.display === 'block') {
            closeModal();
        }
    });
});

