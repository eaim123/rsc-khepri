#include <arpa/inet.h>
#include <errno.h>
#include <net/if.h>
#include <net/if_arp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

static int parse_mac(
    const char *text,
    unsigned char mac[6]
) {
    unsigned int values[6];

    if (
        sscanf(
            text,
            "%2x:%2x:%2x:%2x:%2x:%2x",
            &values[0],
            &values[1],
            &values[2],
            &values[3],
            &values[4],
            &values[5]
        ) != 6
    ) {
        return -1;
    }

    for (int i = 0; i < 6; i++) {
        if (values[i] > 255) {
            return -1;
        }

        mac[i] = (unsigned char)values[i];
    }

    /*
     * I/G bit:
     * 0 = Individual / Unicast
     * 1 = Group / Multicast
     */
    if (mac[0] & 0x01) {
        fprintf(
            stderr,
            "ERROR: la MAC debe ser Individual / Unicast.\n"
        );

        return -1;
    }

    return 0;
}


static int read_mac(
    int sock,
    const char *interface,
    unsigned char mac[6]
) {
    struct ifreq ifr;

    memset(
        &ifr,
        0,
        sizeof(ifr)
    );

    strncpy(
        ifr.ifr_name,
        interface,
        IFNAMSIZ - 1
    );

    if (
        ioctl(
            sock,
            SIOCGIFHWADDR,
            &ifr
        ) < 0
    ) {
        return -1;
    }

    memcpy(
        mac,
        ifr.ifr_hwaddr.sa_data,
        6
    );

    return 0;
}


static void print_mac(
    const unsigned char mac[6]
) {
    printf(
        "%02X:%02X:%02X:%02X:%02X:%02X",
        mac[0],
        mac[1],
        mac[2],
        mac[3],
        mac[4],
        mac[5]
    );
}


int main(
    int argc,
    char *argv[]
) {
    if (argc != 3) {
        fprintf(
            stderr,
            "Uso: %s <interfaz> <mac>\n",
            argv[0]
        );

        return 2;
    }

    const char *interface = argv[1];
    const char *requested_text = argv[2];

    if (
        strlen(interface) == 0
        || strlen(interface) >= IFNAMSIZ
    ) {
        fprintf(
            stderr,
            "ERROR: interfaz inválida.\n"
        );

        return 2;
    }

    if (
        strcmp(
            interface,
            "lo"
        ) == 0
    ) {
        fprintf(
            stderr,
            "ERROR: no se permite modificar loopback.\n"
        );

        return 2;
    }

    unsigned char requested[6];
    unsigned char before[6];
    unsigned char after[6];

    if (
        parse_mac(
            requested_text,
            requested
        ) != 0
    ) {
        fprintf(
            stderr,
            "ERROR: formato de MAC inválido.\n"
        );

        return 2;
    }

    int sock = socket(
        AF_INET,
        SOCK_DGRAM,
        0
    );

    if (sock < 0) {
        perror(
            "socket"
        );

        return 1;
    }

    if (
        read_mac(
            sock,
            interface,
            before
        ) != 0
    ) {
        perror(
            "SIOCGIFHWADDR"
        );

        close(
            sock
        );

        return 1;
    }

    struct ifreq ifr;

    memset(
        &ifr,
        0,
        sizeof(ifr)
    );

    strncpy(
        ifr.ifr_name,
        interface,
        IFNAMSIZ - 1
    );

    ifr.ifr_hwaddr.sa_family =
        ARPHRD_ETHER;

    memcpy(
        ifr.ifr_hwaddr.sa_data,
        requested,
        6
    );

    if (
        ioctl(
            sock,
            SIOCSIFHWADDR,
            &ifr
        ) < 0
    ) {
        perror(
            "SIOCSIFHWADDR"
        );

        close(
            sock
        );

        return 1;
    }

    if (
        read_mac(
            sock,
            interface,
            after
        ) != 0
    ) {
        perror(
            "SIOCGIFHWADDR verification"
        );

        close(
            sock
        );

        return 1;
    }

    close(
        sock
    );

    if (
        memcmp(
            after,
            requested,
            6
        ) != 0
    ) {
        fprintf(
            stderr,
            "ERROR: el kernel no aplicó la MAC solicitada.\n"
        );

        return 1;
    }

    printf(
        "Anterior: "
    );

    print_mac(
        before
    );

    printf(
        "\nActual:   "
    );

    print_mac(
        after
    );

    printf(
        "\n"
    );

    return 0;
}
