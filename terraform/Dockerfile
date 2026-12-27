FROM ubuntu:22.04
RUN apt-get update && apt-get install -y openssh-server python3 ca-certificates curl \
 && mkdir -p /run/sshd /root/.ssh && chmod 700 /root/.ssh
EXPOSE 22
CMD ["/usr/sbin/sshd", "-D", "-e"]
