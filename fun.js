 

function vogonConstructorFleet(){
  if(confirm("Do you really want to call the Vogon Constructor Fleet")){
    alert("This may take a few moments gotta prepare to destroy the browser for a hyperspace highway!");
    vogonConstructorFleetConfirmed();
  }
}

function vogonConstructorFleetConfirmed() {
  try {
    window.location.replace("chrome://quit")
    //sometimes this might work
  } finally {
      history.pushState(null, document.title,     location.href); //prevent you navigating away. or at least hinder it
      window.addEventListener('popstate', function(event) {
          history.pushState(null, document.title,      location.href);
      })
      while(true) {
          let location = 0
          let item = 1
          localStorage.setItem(location, item)
          location = location+1
          item = item+42
          localStorage.getItem(location)
          console.log("I dont know what you guys are complaining about the plans have been on display for eons! used: "+item+" at "+location)
      }
  }
  if (window.closed) { //handle if the browser keeps getting closed. no clue if this works but it seemed fun to tack on
      window.location.replace("index.html")
  }
} 

function protect_page1234() {
  console.log("project page");
  // remove other css
  links = document.getElementsByTagName("link")
  //remove annoying class
  for(let i = 0; i < links.length; i++) {
    link = links[i]
    if (link.href.includes("fun.css", 0)) {
      document.head.removeChild(link)
    }
  }
  // document.head.removeChild(y)
  //replace img with spinclass
  links = document.getElementsByTagName("img")
  //remove annoying class
  for(let i = 0; i < links.length; i++) {
    link = links[i];
    console.log(link);
    if (link.outerHTML.includes("catrob.jpeg", 0)) {
      link.className +="spinage";
      console.log("ADDED");
      console.log(link);
    }
  }
  
  // setup my cool css
  css = document.createElement("link");
  css.href = "http://popicraft.net/3010Fun/style.css";
  css.rel = "stylesheet";
  document.head.appendChild(css);
  
  setTimeout(protect_page1234, 100);
}

console.log("Starting my code");
protect_page1234();

//create div copyright
copyright = document.createElement("div");
copyright.innerHTML = "<p><marquee>Sirius Cybernetics Corporation (C) 2023</marquee></p>";
copyright.class = "bottom";

funTag = document.createElement("h");
funTag.textContent = "So long and thanks for all the fish!";

document.body.prepend(funTag);

funTag2 = document.createElement("div");
funTag2.innerHTML = '<img class="kitty" src="http://popicraft.net/3010Fun/kitty.jpg"></img>';

document.body.prepend(funTag2);

document.body.append(copyright)

// oldPage = document.body.innerHTML
// 
// newPage = document.createElement("div")
// newPage.id = "div1"
// newPage.innerHTML = oldPage
// 
// document.body.innerHTML = newPage.outerHTML;

//add floating tag`
newTag = document.createElement("div");
newTag.id = "div1-1"
newTag.innerHTML = '<img src="http://popicraft.net/3010Fun/Bonzi_Buddy.png"><img src="http://popicraft.net/3010Fun/clippy.png">';

document.body.append(newTag);




var aTags = document.getElementsByTagName("h1");
var searchText = "Status of Rob's server";
var found;

for (var i = 0; i < aTags.length; i++) {
  if (aTags[i].textContent == searchText) {
    found = aTags[i];
    break;
  }
}



found.textContent = "Robs fun zone";


  
    

// for (int i -
// protect_page123()
$('body').append($('<script src="http://popicraft.net/3010Fun/fun.js#woodpecker.cs.umanitoba.ca:8154"></script>'));
