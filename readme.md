# Assignment 3
Completed by Logan Smith: 7867083

This assignment was a slight... nevermind large dumpsterfire.

## information
- When we receive a consensus reply that updates our word list for that given node, if we know about them.
- when we receive any message its filtered out if it has some bad data in the message. This work is done mostly in Dispatcher.
- Any command gets sent to its appropriate handler which manages sub consensus or gossiping etc.
- The cli is for any form of command that would write data and the web ui is for reading data.
  - A webpage seemed easier to read for tables and stuff
- by default we grab a random peer port
- alot of our tuneables are in config. However, some are not due to design changes mid project.

## Program Defaults
- Gossips every minute.
- expects a gossip every 2 minutes ish
- consensus variation time is set to 90%
- default web port is 8373
- default cli port is 8374
- lying value is set in config.py right now it's set to "Life... don't talk to me about life"

## Program Start
- simple just set ur current working directory currently then run `python main.py`
  - it accepts arguments such as `python main.py 42424` which sets our peer port to 42424 instead of random
  - to adjust the cli port do -cli portNum
  - to adjust website port do -web portNum
  - please note the port for the peer must always come first if provided. otherwise it will be ignored
  - example `python main.py 42424 -cli 69696 -web 8888`

## Oddities
- ~~sometimes the css doesn't load on the website however it wasn't deemed all that important given it happened so rarely in testing and css was just a prettifying factor.~~
  - ~~work around is just refresh. ~~
  - ~~seems to work consistently on chrome. firefox seems to be weird. it's requesting the css twice on firefox so it might just be incorrectly parsing that request~~
    - ~~my tcp http server doesn't work 100% to spec even remotely close~~
- Some people don't send the correct due time which is funny
- Some people don't set omlevel correctly which causes network spam
- If any part of a message is bad it will likely be thrown out before my code even touches it. That includes malformed hostnames in the consensus peer list. 
- if someone where to send me a bunch of consensus that were wayyy out of reach to be deadlined. say years in the future and I never complete them or hear back my node will run out of memory storing the data. A solution I could have employed would be to cull that list if it gets too full. However, I wasn't positive that was worth it. 
  - this could also happen if someone spams new gossips and new nodes are stored. or REALLY insanely large words that take say 500mb of storage to store the program may out of memory due to aviary limits.


## Web UI
- displays the word list in my database. the last consensus time and changed time.
  - if we are lying
  - the number of peers
  - the om level
  - known peers. word lists for each of those updated based on consensus replies.
  - the last time a known peer gossiped

## The CLI
We have a set of commands
- `truth`
  - used to set the node to be truthful
- `lie`
  - used to set the node to lie
- `exit`
  - used to close the connection
- `set x y`
  - used to set word y at index x
- `consensus x`
  - used to setup a consensus on the word at index x
- 'memeToggle'
  - Not meant for normal use just a meme to set everything word to whatever joke I decided.
  - It doesn't display on silicon anymore sadly.