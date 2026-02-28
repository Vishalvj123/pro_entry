const DB_NAME = "GoodsOfflineDB";
const DB_VERSION = 1;
const STORE_NAME = "syncQueue";

let db;

function initDB(){
    return new Promise((resolve, reject) => {

        const request = indexedDB.open(DB_NAME, DB_VERSION);

        request.onupgradeneeded = function(e){
            db = e.target.result;
            if(!db.objectStoreNames.contains(STORE_NAME)){
                db.createObjectStore(STORE_NAME, { keyPath: "id", autoIncrement: true });
            }
        };

        request.onsuccess = function(e){
            db = e.target.result;
            resolve(db);
        };

        request.onerror = function(){
            reject("DB failed");
        };
    });
}

async function addToQueue(data){
    await initDB();
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).add(data);
}

async function getAllQueue(){
    await initDB();
    return new Promise((resolve)=>{
        const tx = db.transaction(STORE_NAME, "readonly");
        const request = tx.objectStore(STORE_NAME).getAll();
        request.onsuccess = ()=> resolve(request.result);
    });
}

async function clearQueue(){
    await initDB();
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).clear();
}
