ARG BUILD_ARCH=amd64
FROM devlikeapro/waha:gows AS base-amd64
FROM devlikeapro/waha:gows-arm AS base-aarch64
FROM base-${BUILD_ARCH}

ENV WHATSAPP_DEFAULT_ENGINE=GOWS \
    WAHA_PRINT_QR=False \
    WAHA_GOWS_DEVICE_REQUIRE_FULL_SYNC=false \
    WHATSAPP_HOOK_EVENTS=message

COPY run.sh /run-addon.sh
RUN chmod a+x /run-addon.sh

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["/run-addon.sh"]
