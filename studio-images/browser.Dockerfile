FROM mcr.microsoft.com/playwright:v1.51.1-noble
WORKDIR /opt/forge
RUN npm install --ignore-scripts --no-audit --no-fund playwright@1.51.1
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
