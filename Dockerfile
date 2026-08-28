FROM kbase/sdkpython:3.8.0
LABEL maintainer="KBase Developer"
# -----------------------------------------

# Insert apt-get instructions here to install any required dependencies for your
# module.

RUN apt-get update && \
    apt-get install -y --no-install-recommends haveged && \
    haveged && \
    apt-get install -y --reinstall ca-certificates && \
    update-ca-certificates --fresh && \
    apt-get install -y --no-install-recommends \
        default-jre-headless perl curl unzip

# Headless AWT: Debian/Ubuntu openjdk ships an accessibility.properties pointing
# at a GNOME assistive-tech bridge that isn't installed, so FastQC's PNG
# rendering throws "java.awt.AWTError: Assistive Technology not found". Drop the
# file for every installed JVM (replaces the java-8-specific rm from the old
# image).
# https://community.jaspersoft.com/questions/1064816/solved-getting-atkswing-errors-running-report
RUN find /etc /usr/lib/jvm -name accessibility.properties -delete 2>/dev/null || true

RUN mkdir -p /kb/data
COPY ./data/index_start.txt /kb/data/
COPY ./data/index_end.txt /kb/data/

RUN mkdir -p /kb/deps
COPY ./deps/install_fastqc.sh /kb/deps/
WORKDIR /kb/deps
RUN ./install_fastqc.sh
# -----------------------------------------

COPY ./ /kb/module
RUN mkdir -p /kb/module/work

WORKDIR /kb/module
RUN mkdir -p ./bin
RUN cp -r /kb/deps/bin/* ./bin/
ENV PATH=/kb/module/bin:$PATH

RUN make

ENTRYPOINT [ "./scripts/entrypoint.sh" ]

CMD [ ]
