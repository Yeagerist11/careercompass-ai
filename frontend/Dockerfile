FROM node:26-slim AS base
WORKDIR /app/frontend
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .

FROM base AS build
RUN npm run build

FROM caddy:2-alpine AS production
COPY --from=build /app/frontend/dist /srv
COPY Caddyfile /etc/caddy/Caddyfile

FROM base AS development
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
