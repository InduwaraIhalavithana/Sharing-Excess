# Lighthouse for local runs (CI uses the GitHub runner's Chrome). Build: docker build -t se-lighthouse loadtests/lighthouse
FROM node:22-bookworm-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends chromium && rm -rf /var/lib/apt/lists/* \
 && npm install -g --silent lighthouse@12.8.2
ENV CHROME_PATH=/usr/bin/chromium
ENTRYPOINT ["lighthouse"]
COPY run.sh /run.sh
