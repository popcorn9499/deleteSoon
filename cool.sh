#!/bin/bash
for (( c=1; c<=10; c +=3 ))
do
    peer=$(($c+9000))
    cli=$(($c+1+9000))
    web=$(($c+2+9000))
    echo "peer ${peer} times"
    echo "cli ${cli} times"
    echo "web ${web} times"
    screen -mSd $c python main.py $peer -cli $cli -web $web
done
