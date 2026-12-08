#!/bin/bash
# deploy to prod. run from your laptop. ask dave for the pem file
# NOTE: make sure you're on the right branch first!!

SERVER=ubuntu@54.201.88.17
KEY=~/Downloads/inventory-prod.pem

scp -i $KEY -r ./* $SERVER:/home/ubuntu/inventory/
ssh -i $KEY $SERVER << 'ENDSSH'
cd /home/ubuntu/inventory
sudo pip3 install -r requirements.txt
sudo pip3 install gunicorn
pkill -f gunicorn
nohup gunicorn -w 4 -b 0.0.0.0:80 app:app > /dev/null 2>&1 &
echo "deployed (probably)"
ENDSSH
