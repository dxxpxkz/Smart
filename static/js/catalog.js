
const catalog = [
  {name:"Sofa", price:500, buy:"https://www.ikea.com"},
  {name:"Bed", price:800, buy:"https://www.amazon.com"},
  {name:"Table", price:300, buy:"https://www.pepperfry.com"}
];

const div = document.getElementById("catalog");
catalog.forEach(item => {
  const btn = document.createElement("button");
  btn.innerText = `${item.name} ($${item.price})`;
  btn.onclick = () => addFurniture(item);
  div.appendChild(btn);
});
