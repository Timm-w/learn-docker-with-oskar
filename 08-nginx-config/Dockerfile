FROM nginx:alpine

# Ersätt standardkonfigurationen med vår egen
COPY default.conf /etc/nginx/conf.d/default.conf

# Kopiera in webbplatsen
COPY html/ /usr/share/nginx/html/

EXPOSE 80
