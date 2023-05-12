FROM kbase/sdkbase2:python
MAINTAINER KBase Developer
# -----------------------------------------

# Insert apt-get instructions here to install
# any required dependencies for your module.

# the base image really needs an update
RUN apt-key adv --keyserver keyserver.ubuntu.com --recv-keys 112695A0E562B32A
RUN apt-key adv --keyserver keyserver.ubuntu.com --recv-keys 54404762BBB6E853
RUN echo "deb http://security.debian.org/debian-security stable-security/updates main" > /etc/apt/sources.list
# disable the old expired X3 cert and then force an update below
RUN sed -i '/^mozilla\/DST_Root_CA_X3/s/^/!/' /etc/ca-certificates.conf

# TODO update to just `apt` when base image updated
RUN apt-get update -y
RUN apt-get upgrade -y
# 2nd update for certs
RUN apt-get update -y
RUN apt-get install -y ant
RUN update-ca-certificates -f

RUN mkdir -p /kb/data
COPY ./data/index_start.txt /kb/data/
COPY ./data/index_end.txt /kb/data/

RUN mkdir -p /kb/deps
COPY ./deps/install_fastqc.sh /kb/deps/
WORKDIR /kb/deps
RUN ./install_fastqc.sh

# WEIRD: https://community.jaspersoft.com/questions/1064816/solved-getting-atkswing-errors-running-report
RUN rm -f /usr/lib/jvm/java-8-openjdk-amd64/jre/lib/accessibility.properties && \
    rm -f /etc/java-8-openjdk/accessibility.properties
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
