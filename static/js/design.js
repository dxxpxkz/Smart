
let scene = new THREE.Scene();
let camera = new THREE.PerspectiveCamera(75, window.innerWidth/window.innerHeight, 0.1, 1000);
let renderer = new THREE.WebGLRenderer();

renderer.setSize(window.innerWidth, 500);
document.getElementById("canvas").appendChild(renderer.domElement);

camera.position.set(10,10,15);

let room = new THREE.Mesh(
  new THREE.BoxGeometry(10,5,10),
  new THREE.MeshBasicMaterial({ wireframe:true })
);
scene.add(room);

let objects = [];
let totalCost = 0;

function addFurniture(item){
  let mesh = new THREE.Mesh(
    new THREE.BoxGeometry(2,1,1),
    new THREE.MeshStandardMaterial({ color: Math.random()*0xffffff })
  );
  mesh.userData = item;
  mesh.position.y = -2;
  scene.add(mesh);
  objects.push(mesh);
  totalCost += item.price;
  document.getElementById("cost").innerText = totalCost;
}

function updateRoom(){
  let w = document.getElementById("width").value;
  let l = document.getElementById("length").value;
  room.scale.set(w/10,1,l/10);
}

function switch2D(){
  camera.position.set(0,20,0);
  camera.lookAt(0,0,0);
}

function switch3D(){
  camera.position.set(10,10,15);
}

function saveDesign(){
  let data = objects.map(o => ({ name:o.userData.name, pos:o.position }));
  fetch("/save", {
    method:"POST",
    headers:{ "Content-Type":"application/json" },
    body: JSON.stringify({
      roomType: document.getElementById("roomType").value,
      design: data,
      cost: totalCost
    })
  });
}

function exportDesign(){
  let a = document.createElement("a");
  a.download = "design.png";
  a.href = renderer.domElement.toDataURL();
  a.click();
}

scene.add(new THREE.AmbientLight(0xffffff));
function animate(){
  requestAnimationFrame(animate);
  renderer.render(scene,camera);
}
animate();
