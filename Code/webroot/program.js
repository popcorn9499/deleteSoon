function loggedIn() {
  var loginPrompt = document.getElementById("loginPrompt");
  var createTweetPrompt = document.getElementById("CreateTweet");
  var tweetsTable = document.getElementById("Tweets");
  loginPrompt.style.display = "none";
  createTweetPrompt.style.display="block";
  tweetsTable.style.display="block";
  getTweets();
}

function loggedOut() {
  var loginPrompt = document.getElementById("loginPrompt");
  var createTweetPrompt = document.getElementById("CreateTweet");
  var tweetsTable = document.getElementById("Tweets");
  loginPrompt.style.display = "block";
  createTweetPrompt.style.display="none";
  tweetsTable.style.display="none";
}

function checkLogin() {
  var xhr = new XMLHttpRequest();
  xhr.onreadystatechange = function() {
    if (xhr.readyState == XMLHttpRequest.DONE) {
      console.log(xhr.responseText);
      if (xhr.status != 200) {
        //alert("Invalid Username or Password");
      } else {
        loggedIn();
      }
    }
  }
  xhr.withCredentials = true;


  xhr.open('GET', '/api/login');
  xhr.send("AM I LOGGED IN");
}

function logout() {
  console.log("logout pressed");
  var xhr = new XMLHttpRequest();
  xhr.open("DELETE", "/api/login")
  xhr.withCredentials = true;
  xhr.onreadystatechange = function() {
    if (xhr.readyState == XMLHttpRequest.DONE) {
      console.log(xhr.responseText);
      if (xhr.status != 200) {
        alert("Failed to logout");
      } else {
        //bring back login prompt
        loggedOut();
      }
    }
  }
  xhr.send()
}

function loginPressed() {
  //console.log(e.target.id); // Get ID of Clicked Element
  console.log("login pressed");
  var xhr = new XMLHttpRequest();
  xhr.onreadystatechange = function() {
    if (xhr.readyState == XMLHttpRequest.DONE) {
      console.log(xhr.responseText);
      if (xhr.status == 200) {
        loggedIn();
      } else {
        alert("Invalid Username or Password");
      }
    }
  }
  xhr.withCredentials = true;
  var userBox = document.getElementById("Username"); //create a login json string
  var passBox = document.getElementById("Password");
  var response = {"Username": userBox.value, "Password": passBox.value};

  xhr.open('POST', '/api/login');
  xhr.send(JSON.stringify(response));  
}

function sendTweet() {
  console.log("SENDING TWEET");
  var xhr = new XMLHttpRequest();
  xhr.open("POST", "/api/tweet");
  xhr.onreadystatechange = function() {
    if (xhr.readyState == XMLHttpRequest.DONE) {
      console.log(xhr.responseText);
      if (xhr.status == 200) {
        tweet = JSON.parse(xhr.responseText);
        addTweet(tweet["message"], tweet["author"],tweet["id"], true);
      } else {
        alert("Tweet not sent! Probably should login again. maybe logout and back in");
      }
    }
  }
  xhr.withCredentials = true;
  //generate json for sent tweet
  var textbox = document.getElementById("MakeTweet");
  var tweet = textbox.value;
  var response = {"Tweet": tweet};
  xhr.send(JSON.stringify(response));
}


function deleteTweet(event) {
  console.log("delete tweet");
  var xhr = new XMLHttpRequest();
  xhr.onreadystatechange = function() {
    if (xhr.readyState == XMLHttpRequest.DONE) {
      console.log(xhr.responseText);
      if (xhr.status != 200) {
        alert("Failed to delete tweet");
      } else {
        console.log("deleted tweet");
        table = document.getElementById("Tweets");
        console.log(event.parentNode);
        table.removeChild(event.parentNode.parentNode);
      }
    }
  }
  id = event.id;
  xhr.withCredentials = true;
  xhr.open("DELETE", `/api/tweet/${id}`);
  xhr.send();
}



function getTweets() {
  var xhr = new XMLHttpRequest();
  xhr.open("GET", "/api/tweet")
  xhr.withCredentials = true;

  xhr.onreadystatechange = function() {
    if (xhr.readyState == XMLHttpRequest.DONE) {
      console.log(xhr.responseText);
      if (xhr.status == 200) {
        clearTweets(); //clearing table before refilling
        //fill tweets to table
        responseTweets = JSON.parse(xhr.responseText);
        
        tweets = responseTweets["Tweets"];
        deleteableAcc = responseTweets["DeleteableAccount"]
        for (var i = 0; i < tweets.length; i++){
          deleteable = tweets[i]["author"] == deleteableAcc;
          addTweet(tweets[i]["message"], tweets[i]["author"],tweets[i]["id"], deleteable); 
        }
      }
    }
  }
  xhr.send()
}

function clearTweets() {
  table = document.getElementById("Tweets");
  table.innerHTML = "";
}

function addTweet(message, author, id, deletable) {
  table = document.getElementById("Tweets");
  elem = document.createElement("tr");
  deleteButton = "";
  if (deletable) {
    deleteButton = `<td><Button id=${id} onclick="deleteTweet(this);">DELETE</Button></td>`;
  }
  elem.innerHTML = `<td>${message}</td> <td>${author}</td> ${deleteButton}`;
  table.appendChild(elem);
}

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


document.addEventListener('readystatechange', event => { 
  // When window loaded ( external resources are loaded too- `css`,`src`, etc...) 
  if (event.target.readyState === "complete") {
    console.log("Finished loading");
    checkLogin();
    getTweets();
  }
});