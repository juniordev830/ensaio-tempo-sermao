use strict;
use warnings;
use utf8;
use JSON::PP qw(decode_json);
use constant MAX_TIMESTAMP_SECONDS => 2_147_483_647;

binmode STDIN, ':raw';
binmode STDOUT, ':encoding(UTF-8)';
binmode STDERR, ':encoding(UTF-8)';

sub timestamp {
    my ($seconds) = @_;
    return sprintf "%02d:%02d:%02d.000", int($seconds / 3600),
        int($seconds / 60) % 60, $seconds % 60;
}

sub start_offset {
    return 0 unless @_;
    my ($option, $value) = @_;
    die "Uso: perl capitulos.pl [--inicio-segundos N]; informe um inteiro de 0 a 86400.\n"
        unless @_ == 2 && $option eq '--inicio-segundos'
            && $value =~ /\A0*([0-9]{1,5})\z/ && $1 <= 86400;
    return 0 + $1;
}

sub chapters {
    my ($report, $offset) = @_;
    die "O relatório precisa conter uma lista de blocos.\n"
        unless ref($report) eq 'HASH' && ref($report->{blocos}) eq 'ARRAY';

    my @cues;
    for my $block (@{$report->{blocos}}) {
        die "Bloco sem nome ou duração válida.\n"
            unless ref($block) eq 'HASH' && defined($block->{nome})
                && !ref($block->{nome}) && $block->{nome} =~ /\S/
                && defined($block->{segundos}) && !ref($block->{segundos})
                && $block->{segundos} =~ /\A[0-9]+\z/;
        # Check before numeric coercion, keeping calculations in portable signed integers.
        my $duration = "$block->{segundos}";
        $duration =~ s/\A0+(?=[0-9])//;
        die "Duração acumulada excede o limite WebVTT deste conversor.\n"
            if length($duration) > 10
                || (length($duration) == 10 && $duration gt '2147483647')
                || $duration > MAX_TIMESTAMP_SECONDS - $offset;
        my $title = $block->{nome};
        # Espaços, tabs e CR/LF são normalizados; outros controles
        # não pertencem a um título de capítulo interoperável.
        die "Título contém caractere de controle inválido.\n"
            if $title =~ /[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]/;
        next if $duration == 0;
        $title =~ s/\s+/ /g;
        $title =~ s/&/&amp;/g;
        $title =~ s/</&lt;/g;
        $title =~ s/>/&gt;/g;
        my $end = $offset + $duration;
        push @cues, timestamp($offset) . ' --> ' . timestamp($end) . "\n$title\n";
        $offset = $end;
    }
    return join("\n", "WEBVTT\n", @cues);
}

my $ok = eval {
    my $offset = start_offset(@ARGV);
    my $input = '';
    while (1) {
        my $chunk;
        my $read = read(STDIN, $chunk, 8192);
        die "Não foi possível ler a entrada padrão.\n" unless defined $read;
        last if $read == 0;
        $input .= $chunk;
        die "Entrada excede o limite de 1.000.000 bytes.\n"
            if length($input) > 1_000_000;
    }
    my $report = eval { decode_json($input) };
    die "JSON inválido.\n" if $@;
    print chapters($report, $offset);
    1;
};
unless ($ok) {
    print STDERR "Erro ao gerar capítulos: $@";
    exit 2;
}
