FROM python:3.15 AS build_base

RUN mkdir -m 0755 -p /venv /static
RUN python -m venv /venv
RUN useradd --create-home --shell /bin/bash --home-dir /app wishlists
RUN chown -R wishlists:wishlists /venv /static
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

USER wishlists
WORKDIR /app

ENV PATH="/venv/bin:$PATH"

COPY --chown=wishlists:wishlists pyproject.toml /app/

RUN pip install --no-cache-dir . .[production]

######################
##### Prod Image #####
######################
FROM python:3.15-slim AS production
ARG UID=1000

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 libxml2 && \
    rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid ${UID} --shell /bin/bash --home-dir /app wishlists
RUN mkdir -m 0755 /static && chown -R wishlists:wishlists /static

USER wishlists
WORKDIR /app

COPY --chown=wishlists:wishlists --from=build_base /venv /venv
ENV PATH="/venv/bin:$PATH"

COPY --chown=wishlists:wishlists . /app
RUN pip install --no-cache-dir ".[production]"

CMD ["uwsgi", "--ini", "uwsgi.ini"]

#####################
##### Dev Image #####
#####################
FROM python:3.15 AS dev

RUN wget -qO /usr/bin/uwsgitop https://raw.githubusercontent.com/xrmx/uwsgitop/refs/heads/master/uwsgitop \
    && chmod +x /usr/bin/uwsgitop

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libpq-dev postgresql-client \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/bash --home-dir /home/wishlists wishlists
USER wishlists
WORKDIR /app

COPY --chown=wishlists:wishlists --from=build_base /static /static
COPY --chown=wishlists:wishlists --from=build_base /venv /venv
ENV PATH="/venv/bin:$PATH"

COPY --chown=wishlists:wishlists pyproject.toml /app/

USER wishlists
RUN pip install --no-cache-dir ".[dev]"

WORKDIR /app/wishlists

CMD ["/app/wishlists/manage.py", "runserver", "0.0.0.0:8000"]

######################
##### Test Image #####
######################
# Dev image plus a headless browser for the Selenium functional tests (docker-compose.test.yml).
FROM dev AS test

ARG TARGETARCH
ARG GECKODRIVER_VERSION=0.36.0

USER root
# Selenium looks for "firefox" on PATH, which the firefox-esr package may only provide as "firefox-esr".
RUN apt-get update && \
    apt-get install -y --no-install-recommends firefox-esr \
    && rm -rf /var/lib/apt/lists/* \
    && { command -v firefox >/dev/null || ln -s /usr/bin/firefox-esr /usr/local/bin/firefox; }

# Debian doesn't package geckodriver, so fetch the pinned release for this CPU architecture.
RUN case "${TARGETARCH:-amd64}" in \
    amd64) gecko_arch=linux64 ;; \
    arm64) gecko_arch=linux-aarch64 ;; \
    *) echo "Unsupported architecture: ${TARGETARCH}" >&2; exit 1 ;; \
    esac \
    && wget -qO- "https://github.com/mozilla/geckodriver/releases/download/v${GECKODRIVER_VERSION}/geckodriver-v${GECKODRIVER_VERSION}-${gecko_arch}.tar.gz" \
    | tar -xz -C /usr/local/bin geckodriver \
    && chmod +x /usr/local/bin/geckodriver \
    && geckodriver --version | head -1 \
    && firefox-esr --version

USER wishlists

# Use the browser and driver installed above rather than letting Selenium Manager download its own,
# and make functional tests fail (not skip) if the browser can't start.
ENV SE_OFFLINE=true \
    MOZ_HEADLESS=1 \
    REQUIRE_BROWSER=1

CMD ["python", "manage.py", "test", "accounts", "lists", "functional_tests", "--settings=wishlists.settings.compose"]
