FROM mcr.microsoft.com/playwright:v1.51.1-noble
WORKDIR /opt/forge
RUN npm install --ignore-scripts --no-audit --no-fund playwright@1.51.1 react@19.1.0 react-dom@19.1.0 vite@6.3.6 typescript@5.8.3 express@5.1.0
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
