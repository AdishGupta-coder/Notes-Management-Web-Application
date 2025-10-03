let perms = window.perms
document.getElementById('editor').disabled = (perms === "False");
document.getElementById('save').disabled = (perms === "False");
document.getElementById('inputGroupSelect04').disabled = (perms === "False");
document.getElementById('filename').disabled = (perms === "False");

let privacy = window.privacy
if (privacy != "None"){
    document.getElementById('inputGroupSelect04').value = privacy;
}

if(window.name != "None") {
    document.getElementById('filename').value = window.name;
}


async function saveFile() {
    console.log("Save button clicked");

    let content = document.getElementById('editor').value;
    let filename = (document.getElementById('filename').value);
    let privacy = document.getElementById('inputGroupSelect04').value;
    let method = document.getElementById('method').value;
    let id = window.id

    console.log("Privacy:", privacy);
    console.log("Filename:", filename);
    console.log("ID:", id);

    if (privacy != "public" && privacy != "private") {
        alert("Please select privacy setting");
        return;
    }

    if (filename === "") {
        alert("Please provide a filename");
        return;
    }

    const response = await fetch('/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content, filename, privacy, id, method })
    });

    let result = await response.json();
    document.getElementById('status').innerText = result.message;
    document.getElementById('status').style.color = result.color;
    setTimeout(function(){document.getElementById('status').innerText = "";}, 4000);
    return;
}
console.log("Script loaded");