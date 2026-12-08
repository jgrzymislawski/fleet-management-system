FROM node:24-alpine AS build

WORKDIR /app

COPY . .

ARG VITE_API_URL=/api/

ENV VITE_API_URL=${VITE_API_URL}

RUN npm ci && npm run build && rm -rf node_modules

FROM nginx:alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
