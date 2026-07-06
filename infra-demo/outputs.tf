output "demo_public_ip" {
  description = "The public Elastic IP address of the EC2 instance"
  value       = aws_eip.demo_ip.public_ip
}

output "demo_public_dns" {
  description = "The public DNS record of the EC2 instance"
  value       = aws_eip.demo_ip.public_dns
}

output "ssh_command" {
  description = "Command to SSH connect to the EC2 server"
  value       = "ssh -i path/to/your/key.pem ubuntu@${aws_eip.demo_ip.public_ip}"
}
