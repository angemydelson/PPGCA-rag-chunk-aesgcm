# Multi-stage build — contexto = pasta frontend/

FROM node:20-alpine AS builder

LABEL maintainer="IAgent UFFS"
LABEL description="Frontend React — IAgent UFFS"

WORKDIR /app

COPY package*.json ./

RUN npm install && npm install typescript@5.2.2 && npm install -g typescript@5.2.2

COPY . .

RUN npm run build

FROM nginx:alpine

RUN apk add --no-cache wget

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
