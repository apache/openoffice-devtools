FROM ubuntu:20.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt update && apt dist-upgrade -y
RUN apt update && apt install -y build-essential g++ gcc bison flex gawk m4 pkg-config \
       libarchive-zip-perl liblwp-protocol-https-perl libxml-parser-perl \
       libwww-perl libcrypt-ssleay-perl \
       libcups2-dev libpam0g-dev gperf libfreetype6-dev libfontconfig1-dev \
       libxaw7-dev libxrandr-dev libxinerama-dev libxrender-dev \
       libgtk2.0-dev libgdk-pixbuf2.0-dev libgconf2-dev \
       libidl-dev libdbus-glib-1-dev libgstreamer-plugins-base1.0-dev \
       libgl1-mesa-dev libglu1-mesa-dev \
       openjdk-8-jdk ant junit junit4 \
       patch git autoconf wget rpm zip unzip

RUN wget https://dlcdn.apache.org/ant/binaries/apache-ant-1.10.18-bin.tar.bz2
RUN tar xvf apache-ant-1.10.18-bin.tar.bz2
RUN mkdir -p /usr/local/share/java/
RUN mv apache-ant-1.10.18 /usr/local/share/java/apache-ant-1.10
ENV ANT_HOME=/usr/local/share/java/apache-ant-1.10

# configure needs autoconf 2.71 or later; Ubuntu 20.04 ships 2.69.
RUN wget https://ftp.gnu.org/gnu/autoconf/autoconf-2.72.tar.gz
RUN tar xvf autoconf-2.72.tar.gz
WORKDIR /autoconf-2.72
RUN ./configure --prefix=/usr/local; make install

WORKDIR /
RUN wget https://github.com/jimjag/dmake/archive/v4.13.2/dmake-4.13.2.tar.gz
RUN tar xvf dmake-4.13.2.tar.gz
WORKDIR /dmake-4.13.2
RUN ./configure --prefix=/usr/local; make install

WORKDIR /
RUN wget https://github.com/jimjag/epm/archive/v5.1.1/epm-5.1.1.tar.gz
RUN tar xvf epm-5.1.1.tar.gz
WORKDIR epm-5.1.1
RUN ./configure --prefix=/usr/local ; make -i install
