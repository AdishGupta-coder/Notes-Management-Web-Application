let input = document.querySelector('#usersearch');
input.addEventListener('input', async function() {
    let username = input.value;
    if (username) {
        let response = await fetch('/discover', {method: 'POST', headers: {'Content-Type': 'application/json'},body: JSON.stringify({ q: username })});
        let list = await response.text();
        document.querySelector('#userul').innerHTML = list;
    } 
    else {
        document.querySelector('ul').innerHTML = '';
    }
});
