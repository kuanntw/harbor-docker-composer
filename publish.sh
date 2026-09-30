#!/usr/bin/env sh
set -eu

# Build from a prepared release context. Run the PHP encryption procedure first
# when the release contract requires encrypted application code.
context=${BUILD_CONTEXT:-..}
registry=${HARBOR_REGISTRY:?set HARBOR_REGISTRY}
project=${HARBOR_PROJECT:?set HARBOR_PROJECT}
tag=${RELEASE_TAG:?set RELEASE_TAG}
image_base="$registry/$project"

build_push() {
  name=$1
  dockerfile=$2
  docker build --pull -f "$context/$dockerfile" -t "$image_base/$name:$tag" "$context"
  docker push "$image_base/$name:$tag"
}

build_push app "${APP_DOCKERFILE:-docker/php/Dockerfile.release}"
build_push nginx "${NGINX_DOCKERFILE:-docker/nginx/Dockerfile}"
build_push db "${DB_DOCKERFILE:-docker/mariadb/Dockerfile}"
build_push backup "${BACKUP_DOCKERFILE:-docker/backup/Dockerfile}"
build_push monitor "${MONITOR_DOCKERFILE:-docker/monitor/Dockerfile}"
build_push logrotate "${LOGROTATE_DOCKERFILE:-docker/logrotate/Dockerfile}"

echo "published $image_base/*:$tag"
